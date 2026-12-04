#!/usr/bin/env python3
"""
crowd_controller.py
--------------------------------------------------------------------
Ryu SDN controller for the 5-switch triple-path topology.
Listens to MQTT for risk-level alerts (the real pipeline) and also
exposes a REST API (for manual testing).

    Camera -> OpenCV -> SSD MobileNetV2 -> Risk Score
           -> JSON packet -> MQTT (topic "crowd/alerts")
           -> THIS CONTROLLER -> installs SDN route

    HIGH   -> s1-s2-s4 (fast, low latency)
    MEDIUM -> s1-s5-s4 (balanced)
    LOW    -> s1-s3-s4 (energy efficient / green)

REST API (manual testing / debugging):
    POST http://127.0.0.1:8080/route/HIGH
    POST http://127.0.0.1:8080/route/MEDIUM
    POST http://127.0.0.1:8080/route/LOW
    GET  http://127.0.0.1:8080/status
--------------------------------------------------------------------
Run with (inside the ryu-venv, mosquitto already running):
    source ~/ryu-venv/bin/activate
    ryu-manager --verbose crowd_controller.py
(start this BEFORE you start topology.py)
--------------------------------------------------------------------
"""

import json

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ether_types
from ryu.lib import hub
from ryu.app.wsgi import ControllerBase, WSGIApplication, route, Response

import paho.mqtt.client as mqtt

# ---------------------------------------------------------------
# Port map for topology.py. Verify anytime with:
#   sh ovs-ofctl -O OpenFlow13 show s1   (inside Mininet CLI)
# ---------------------------------------------------------------
S1_DPID, S2_DPID, S3_DPID, S4_DPID, S5_DPID = 1, 2, 3, 4, 5

S1_TO_S2 = 4   # fast     (HIGH)
S1_TO_S5 = 5   # balanced (MEDIUM)
S1_TO_S3 = 6   # green    (LOW)
S4_TO_SERVER = 4

MQTT_BROKER_HOST = "127.0.0.1"
MQTT_BROKER_PORT = 1883
MQTT_TOPIC = "crowd/alerts"

crowd_controller_instance_name = "crowd_controller_api_app"


class CrowdController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]
    _CONTEXTS = {"wsgi": WSGIApplication}

    def __init__(self, *args, **kwargs):
        super(CrowdController, self).__init__(*args, **kwargs)
        self.mac_to_port = {}
        self.datapaths = {}
        self.current_risk = "LOW"

        wsgi = kwargs["wsgi"]
        wsgi.register(RiskRoutingController,
                       {crowd_controller_instance_name: self})

        self.mqtt_thread = hub.spawn(self._start_mqtt_client)

    def _start_mqtt_client(self):
        client = mqtt.Client()
        client.on_connect = self._on_mqtt_connect
        client.on_message = self._on_mqtt_message

        self.logger.info(
            "Connecting to MQTT broker at %s:%s ...",
            MQTT_BROKER_HOST, MQTT_BROKER_PORT)
        try:
            client.connect(MQTT_BROKER_HOST, MQTT_BROKER_PORT, keepalive=60)
        except Exception as e:
            self.logger.error("MQTT connect failed: %s", e)
            return
        client.loop_forever()

    def _on_mqtt_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.logger.info("MQTT connected. Subscribing to '%s'", MQTT_TOPIC)
            client.subscribe(MQTT_TOPIC)
        else:
            self.logger.error("MQTT connect returned code %s", rc)

    def _on_mqtt_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            self.logger.warning("Bad MQTT payload, ignoring: %s", e)
            return

        risk_level = payload.get("risk_level")
        node_id = payload.get("node_id", "unknown")
        if not risk_level:
            self.logger.warning("MQTT message missing risk_level: %s", payload)
            return

        self.logger.info(
            "MQTT alert from %s: risk_level=%s", node_id, risk_level)
        self.apply_risk_route(risk_level)

    @set_ev_cls(ofp_event.EventOFPStateChange,
                [MAIN_DISPATCHER, CONFIG_DISPATCHER])
    def _state_change_handler(self, ev):
        datapath = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            self.datapaths[datapath.id] = datapath
            self.logger.info("Switch connected: dpid=%s", datapath.id)
        elif datapath.id in self.datapaths:
            del self.datapaths[datapath.id]
            self.logger.info("Switch disconnected: dpid=%s", datapath.id)

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                           ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)

    def add_flow(self, datapath, priority, match, actions, buffer_id=None):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(
            ofproto.OFPIT_APPLY_ACTIONS, actions)]
        if buffer_id:
            mod = parser.OFPFlowMod(datapath=datapath, buffer_id=buffer_id,
                                     priority=priority, match=match,
                                     instructions=inst)
        else:
            mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                     match=match, instructions=inst)
        datapath.send_msg(mod)

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        dpid = datapath.id
        in_port = msg.match["in_port"]

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocols(ethernet.ethernet)[0]
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        dst = eth.dst
        src = eth.src
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][src] = in_port

        if dst in self.mac_to_port[dpid]:
            out_port = self.mac_to_port[dpid][dst]
        else:
            out_port = ofproto.OFPP_FLOOD

        actions = [parser.OFPActionOutput(out_port)]

        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst)
            self.add_flow(datapath, 1, match, actions)

        data = None
        if msg.buffer_id == ofproto.OFP_NO_BUFFER:
            data = msg.data

        out = parser.OFPPacketOut(
            datapath=datapath, buffer_id=msg.buffer_id,
            in_port=in_port, actions=actions, data=data)
        datapath.send_msg(out)

    def apply_risk_route(self, risk_level):
        risk_level = risk_level.upper()
        s1 = self.datapaths.get(S1_DPID)
        s4 = self.datapaths.get(S4_DPID)

        if not s1 or not s4:
            self.logger.warning(
                "s1/s4 not connected yet, cannot install route override")
            return False

        parser = s1.ofproto_parser

        if risk_level == "HIGH":
            out_port_s1 = S1_TO_S2
        elif risk_level == "MEDIUM":
            out_port_s1 = S1_TO_S5
        elif risk_level == "LOW":
            out_port_s1 = S1_TO_S3
        else:
            self.logger.warning("Unknown risk level: %s", risk_level)
            return False

        prio = 100
        match = parser.OFPMatch(eth_type=0x0800)

        self.add_flow(s1, prio, match, [parser.OFPActionOutput(out_port_s1)])
        self.add_flow(s4, prio, match, [parser.OFPActionOutput(S4_TO_SERVER)])

        self.current_risk = risk_level
        self.logger.info(
            "Applied %s route: s1->port%s, priority=%s",
            risk_level, out_port_s1, prio)
        return True


class RiskRoutingController(ControllerBase):
    def __init__(self, req, link, data, **config):
        super(RiskRoutingController, self).__init__(req, link, data, **config)
        self.crowd_app = data[crowd_controller_instance_name]

    @route("crowd", "/route/{risk_level}", methods=["POST"])
    def set_route(self, req, **kwargs):
        risk_level = kwargs["risk_level"]
        ok = self.crowd_app.apply_risk_route(risk_level)
        body = json.dumps({"applied": ok, "risk_level": risk_level.upper()})
        return Response(content_type="application/json", body=body)

    @route("crowd", "/status", methods=["GET"])
    def get_status(self, req, **kwargs):
        body = json.dumps({
            "current_risk": self.crowd_app.current_risk,
            "connected_switches": list(self.crowd_app.datapaths.keys()),
        })
        return Response(content_type="application/json", body=body)
