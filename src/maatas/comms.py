"""LoRa wireless protocol, automatic link recovery, and inter-ASV message bus (PDR Sec 5.6 & 5.7.2)."""

from dataclasses import dataclass, field
from enum import Enum
import json
from typing import Dict, List, Optional


class PacketType(str, Enum):
    HEARTBEAT = "HEARTBEAT"
    CANDIDATE_ANOMALY = "CANDIDATE_ANOMALY"
    VERIFY_REQUEST = "VERIFY_REQUEST"
    VERIFY_CORROBORATED = "VERIFY_CORROBORATED"
    VERIFY_REJECTED = "VERIFY_REJECTED"
    TARGET_CONFIRMED = "TARGET_CONFIRMED"
    RTH_DISTRESS = "RTH_DISTRESS"
    GPS_BEACON_EMERGENCY = "GPS_BEACON_EMERGENCY"
    ZONE_REASSIGN = "ZONE_REASSIGN"


@dataclass(frozen=True)
class LoRaPacket:
    """Compact LoRa telemetry / coordination packet."""

    sender_id: str
    packet_type: PacketType
    timestamp_s: float
    x_m: float
    y_m: float
    anomaly_nt: float = 0.0
    battery_v: float = 22.2
    note: str = ""
    candidate_id: str = ""

    def to_wire(self) -> str:
        """Serialize to compact JSON payload suitable for LoRa frame (<200 bytes)."""
        payload = {
            "s": self.sender_id,
            "t": self.packet_type.value,
            "ts": round(self.timestamp_s, 2),
            "x": round(self.x_m, 2),
            "y": round(self.y_m, 2),
            "nt": round(self.anomaly_nt, 2),
            "v": round(self.battery_v, 2),
            "cid": self.candidate_id,
            "n": self.note,
        }
        return json.dumps(payload, separators=(",", ":"))


class LoRaTransceiver:
    """Simulated LoRa radio with link-loss resilience and automatic reconnection (PDR Sec 5.7.2)."""

    def __init__(self, node_id: str, reconnect_backoff_s: float = 2.0) -> None:
        self.node_id = node_id
        self.reconnect_backoff_s = reconnect_backoff_s
        self.link_up: bool = True
        self._down_until_s: float = 0.0
        self.tx_queue: List[LoRaPacket] = []
        self.rx_inbox: List[LoRaPacket] = []
        self.reconnect_count: int = 0

    def simulate_link_drop(self, current_time_s: float, duration_s: float) -> None:
        """Simulate temporary RF interference or range fade."""
        self.link_up = False
        self._down_until_s = current_time_s + max(duration_s, self.reconnect_backoff_s)

    def tick(self, current_time_s: float) -> bool:
        """Attempt automatic LoRa reconnection when link is down."""
        if not self.link_up and current_time_s >= self._down_until_s:
            self.link_up = True
            self.reconnect_count += 1
        return self.link_up


class LoRaNetworkBus:
    """Shared RF medium connecting the 3 ASVs and the Ground Control Station (GCS)."""

    def __init__(self) -> None:
        self.nodes: Dict[str, LoRaTransceiver] = {}
        self.packet_log: List[LoRaPacket] = []
        self.gcs_confirmed_targets: List[LoRaPacket] = []

    def register(self, transceiver: LoRaTransceiver) -> None:
        self.nodes[transceiver.node_id] = transceiver

    def broadcast(self, packet: LoRaPacket, current_time_s: float) -> bool:
        """Broadcast packet from sender to all online peers and GCS."""
        sender = self.nodes.get(packet.sender_id)
        if sender is not None and not sender.tick(current_time_s):
            sender.tx_queue.append(packet)
            return False

        # Flush buffered packets first if sender just reconnected
        if sender is not None and sender.tx_queue:
            buffered = list(sender.tx_queue)
            sender.tx_queue.clear()
            for pkt in buffered:
                self._deliver(pkt, current_time_s)

        self._deliver(packet, current_time_s)
        return True

    def _deliver(self, packet: LoRaPacket, current_time_s: float) -> None:
        self.packet_log.append(packet)
        if packet.packet_type == PacketType.TARGET_CONFIRMED:
            self.gcs_confirmed_targets.append(packet)
        for node_id, rx in self.nodes.items():
            if node_id != packet.sender_id and rx.tick(current_time_s):
                rx.rx_inbox.append(packet)
