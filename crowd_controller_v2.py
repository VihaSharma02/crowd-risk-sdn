#!/usr/bin/env python3
"""
crowd_controller_v2.py
--------------------------------------------------------------------
Loop-free, PROACTIVE Ryu controller for the 5-switch topology.

Why v2: the topology has three parallel paths between s1 and s4, so
it contains loops. A learning switch floods unknown/broadcast
packets, and in a looped network that causes a broadcast storm.
This version never floods. It installs fixed rules on every switch
as soon as the switch connects:

  * Static rules (never change)
      - s1 delivers traffic for cam1/cam2/cam3 to their local ports
      - s4 delivers traffic for the server to its local port
      - s2, s5, s3 are simple pass-through core switches
      - ARP always follows the fast path (s1-s2-s4), a fixed tree

  * Risk rules (change with the risk level)
      - s1: traffic to the server leaves via the chosen core path
      - s4: traffic back to the cameras returns via the same path
          HIGH   -> s1-s2-s4  (fast,     ~4 ms round trip)
          MEDIUM -> s1-s5-s4  (balanced, ~32 ms round trip)
          LOW    -> s1-s3-s4  (green,    ~80 ms round trip)

Risk level arrives via MQTT (topic crowd/alerts, JSON with a
"risk_level" field) or via REST:
    POST http://127.0.0.1:8080/route/HIGH   (or MEDIUM / LOW)
    GET  http://127.0.0.1:8080/status

Run (inside the ryu-venv, mosquitto running):
    ryu-manager --ofp-tcp-listen-port 6633 crowd_controller_v2.py
--------------------------------------------------------------------
"""

import json

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib import hub
from ryu.app.wsgi import ControllerBase, WSGIApplication, route, Response

import paho.mqtt.client as mqtt

MQTT_HOST = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC = "crowd/alerts"
APP_NAME = "crowd_controller_api_app"

DEFAULT_RISK = "LOW"

# ---------------------------------------------------------------
# Addressing and port map. Must match the link order in topology.py
#   s1: 1,2,3 = cam1,cam2,cam3 | 4 -> s2 | 5 -> s5 | 6 -> s3
#   s2/s5/s3: 1 -> s1 | 2 -> s4
#   s4: 1 <- s2 | 2 <- s5 | 3 <- s3 | 4 -> server
# ---------------------------------------------------------------
CAMS = {"10.0.0.1": 1, "10.0.0.2": 2, "10.0.0.3": 3}   # ip -> port on s1
SERVER_IP = "10.0.0.4"

S1_CORE = {"HIGH": 4, "MEDIUM": 5, "LOW": 6}   # s1 port toward each path
S4_CORE = {"HIGH": 1, "MEDIUM": 2, "LOW": 3}   # s4 port toward each path
S4_SERVER_PORT = 4
CORE = {2: (1, 2), 5: (1, 2), 3: (1, 2)}       # dpid -> (port to s1, to s4)

ETH_IP = 0x0800
ETH_ARP = 0x0806


def _ip_rule(dst, port):
    return {"priority": 100,
            "match": {"eth_type": ETH_IP, "ipv4_dst": dst},
            "out_port": port}


def _arp_rule(dst, port):
    return {"priority": 100,
            "match": {"eth_type": ETH_ARP, "arp_tpa": dst},
            "out_port": port}


def static_rules():
    """Rules that never change. Returns {dpid: [rule, ...]}."""
    rules = {1: [], 2: [], 3: [], 4: [], 5: []}

    # s1: local delivery to the cameras
    for ip, port in CAMS.items():
        rules[1].append(_ip_rule(ip, port))
        rules[1].append(_arp_rule(ip, port))
    # s1: ARP toward the server always takes the fast path (fixed tree)
    rules[1].append(_arp_rule(SERVER_IP, S1_CORE["HIGH"]))

    # s4: local delivery to the server
    rules[4].append(_ip_rule(SERVER_IP, S4_SERVER_PORT))
    rules[4].append(_arp_rule(SERVER_IP, S4_SERVER_PORT))
    # s4: ARP replies back to the cameras take the fast path
    for ip in CAMS:
        rules[4].append(_arp_rule(ip, S4_CORE["HIGH"]))

    # core switches: pass-through in both directions
    for dpid, (to_s1, to_s4) in CORE.items():
        rules[dpid].append(_ip_rule(SERVER_IP, to_s4))
        rules[dpid].append(_arp_rule(SERVER_IP, to_s4))
        for ip in CAMS:
            rules[dpid].append(_ip_rule(ip, to_s1))
            rules[dpid].append(_arp_rule(ip, to_s1))
    return rules


def risk_rules(risk):
    """Rules that depend on the risk level. Only s1 and s4 change."""
    return {
        1: [_ip_rule(SERVER_IP, S1_CORE[risk])],
        4: [_ip_rule(ip, S4_CORE[risk]) for ip in CAMS],
    }


class CrowdController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]
    _CONTEXTS = {"wsgi": WSGIApplication}

    def __init__(self, *args, **kwargs):
        super(CrowdController, self).__init__(*args, **kwargs)
        self.datapaths = {}
        self.current_risk = DEFAULT_RISK
        kwargs["wsgi"].register(RiskRoutingController, {APP_NAME: self})
        hub.spawn(self._start_mqtt)

    # ---------------- MQTT ----------------
    def _start_mqtt(self):
        client = mqtt.Client()
        client.on_connect = self._on_connect
        client.on_message = self._on_message
        self.logger.info("Connecting to MQTT %s:%s", MQTT_HOST, MQTT_PORT)
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
        except Exception as e:
            self.logger.error("MQTT connect failed: %s", e)
            return
        client.loop_forever()

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.logger.info("MQTT connected. Subscribing to '%s'", MQTT_TOPIC)
            client.subscribe(MQTT_TOPIC)
        else:
            self.logger.error("MQTT connect returned code %s", rc)

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            self.logger.warning("Bad MQTT payload: %s", e)
            return
        risk = payload.get("risk_level") if isinstance(payload, dict) else None
        if not risk:
            self.logger.warning("No risk_level in: %s", payload)
            return
        self.logger.info("MQTT alert from %s: %s",
                         payload.get("node_id", "?"), risk)
        self.apply_risk_route(risk)

    # ---------------- switches ----------------
    @set_ev_cls(ofp_event.EventOFPStateChange,
                [MAIN_DISPATCHER, CONFIG_DISPATCHER])
    def _state_change(self, ev):
        dp = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            self.datapaths[dp.id] = dp
            self.logger.info("Switch connected: dpid=%s", dp.id)
        elif dp.id in self.datapaths:
            del self.datapaths[dp.id]
            self.logger.info("Switch disconnected: dpid=%s", dp.id)

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def _features(self, ev):
        dp = ev.msg.datapath
        self._install(dp, static_rules().get(dp.id, []))
        self._install(dp, risk_rules(self.current_risk).get(dp.id, []))
        self.logger.info("Installed proactive rules on dpid=%s (risk=%s)",
                         dp.id, self.current_risk)

    def _install(self, dp, rules):
        ofp, parser = dp.ofproto, dp.ofproto_parser
        for r in rules:
            match = parser.OFPMatch(**r["match"])
            actions = [parser.OFPActionOutput(r["out_port"])]
            inst = [parser.OFPInstructionActions(
                ofp.OFPIT_APPLY_ACTIONS, actions)]
            dp.send_msg(parser.OFPFlowMod(
                datapath=dp, priority=r["priority"],
                match=match, instructions=inst))

    # ---------------- risk-based routing ----------------
    def apply_risk_route(self, risk):
        risk = str(risk).upper()
        if risk not in S1_CORE:
            self.logger.warning("Unknown risk level: %s", risk)
            return False

        self.current_risk = risk
        new_rules = risk_rules(risk)
        installed = []
        for dpid in (1, 4):
            dp = self.datapaths.get(dpid)
            if dp:
                self._install(dp, new_rules[dpid])
                installed.append(dpid)

        if len(installed) == 2:
            self.logger.info("Applied %s route: s1 -> port %s, s4 -> ports %s",
                             risk, S1_CORE[risk], S4_CORE[risk])
            return True
        self.logger.warning(
            "Risk set to %s but s1/s4 not both connected yet; "
            "rules will be installed when they connect", risk)
        return False


class RiskRoutingController(ControllerBase):
    def __init__(self, req, link, data, **config):
        super(RiskRoutingController, self).__init__(req, link, data, **config)
        self.app = data[APP_NAME]

    @route("crowd", "/route/{risk}", methods=["POST"])
    def set_route(self, req, **kwargs):
        ok = self.app.apply_risk_route(kwargs["risk"])
        return Response(content_type="application/json",
                        body=json.dumps({"applied": ok,
                                         "current_risk": self.app.current_risk}))

    @route("crowd", "/status", methods=["GET"])
    def status(self, req, **kwargs):
        return Response(content_type="application/json", body=json.dumps({
            "current_risk": self.app.current_risk,
            "switches": sorted(self.app.datapaths.keys())}))
