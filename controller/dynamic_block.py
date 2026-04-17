from pox.core import core
import pox.openflow.libopenflow_01 as of
from pox.lib.addresses import IPAddr
from pox.lib.util import dpid_to_str
import time

log = core.getLogger()

THRESHOLD = 20
TIME_WINDOW = 5
BLOCK_DURATION = 30


class DynamicHostBlocker(object):
    
    def __init__(self, connection):
        self.connection = connection
        self.dpid = dpid_to_str(connection.dpid)
        self.mac_to_port = {}
        self.packet_count = {}
        self.blocked_hosts = set()
        
        connection.addListeners(self)
        log.info("[INIT] Controller started")

    def block_host(self, src_ip):
        if src_ip not in self.blocked_hosts:
            self.blocked_hosts.add(src_ip)
            msg = of.ofp_flow_mod()
            msg.priority = 100
            msg.match.dl_type = 0x0800  # IPv4
            msg.match.nw_src = IPAddr(src_ip)
            msg.hard_timeout = BLOCK_DURATION
            msg.actions = []
            self.connection.send(msg)
            
            log_msg = "[BLOCKED] %s" % src_ip
            log.warning(log_msg)
            try:
                with open('/tmp/dynamic_host_blocking.log', 'a') as f:
                    f.write("%s - %s\n" % (time.strftime('%Y-%m-%d %H:%M:%S'), log_msg))
            except:
                pass

    def is_suspicious(self, src_ip):
        now = time.time()
        if src_ip not in self.packet_count:
            self.packet_count[src_ip] = []
        
        self.packet_count[src_ip] = [t for t in self.packet_count[src_ip] if now - t < TIME_WINDOW]
        self.packet_count[src_ip].append(now)
        count = len(self.packet_count[src_ip])
        
        if count > THRESHOLD:
            log.info("[DETECT] %s: %d packets", src_ip, count)
            return True
        return False

    def _handle_PacketIn(self, event):
        try:
            packet = event.parsed
            if not packet:
                return
            
            # Only process IPv4 packets
            if packet.type != 0x0800:
                # Flood non-IPv4
                msg = of.ofp_packet_out()
                msg.data = event.ofp
                msg.actions.append(of.ofp_action_output(port=of.OFPP_FLOOD))
                self.connection.send(msg)
                return
            
            # Safe IPv4 processing
            ip_pkt = packet.payload
            if not hasattr(ip_pkt, 'srcip'):
                return
            
            src_ip = str(ip_pkt.srcip)
            src_mac = packet.src
            dst_mac = packet.dst
            in_port = event.port
            
            self.mac_to_port[src_mac] = in_port
            
            # Check if blocked
            if src_ip in self.blocked_hosts:
                return
            
            # Check if suspicious
            if self.is_suspicious(src_ip):
                self.block_host(src_ip)
                return
            
            # Forward normally
            out_port = self.mac_to_port.get(dst_mac, of.OFPP_FLOOD)
            msg = of.ofp_packet_out()
            msg.data = event.ofp
            msg.actions.append(of.ofp_action_output(port=out_port))
            self.connection.send(msg)
        except Exception as e:
            log.error("Error: %s", str(e))


class DynamicBlockerLauncher(object):
    
    def __init__(self):
        core.openflow.addListeners(self)
        log.info("[READY] Waiting for switches...")
    
    def _handle_ConnectionUp(self, event):
        log.info("[CONNECT] Switch connected")
        DynamicHostBlocker(event.connection)


def launch():
    core.registerNew(DynamicBlockerLauncher)
