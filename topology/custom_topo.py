#!/usr/bin/env python3
"""
Custom Mininet topology for Dynamic Host Blocking System
- 1 Switch (s1)
- 4 Hosts (h1, h2, h3, h4)
"""

from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.topo import Topo
from mininet.link import TCLink
from mininet.log import setLogLevel

class DynamicHostBlockingTopo(Topo):
    def build(self):
        """Create network topology"""
        # Add switch
        s1 = self.addSwitch('s1')
        
        # Add hosts
        h1 = self.addHost('h1', ip='10.0.0.1')
        h2 = self.addHost('h2', ip='10.0.0.2')
        h3 = self.addHost('h3', ip='10.0.0.3')
        h4 = self.addHost('h4', ip='10.0.0.4')
        
        # Connect hosts to switch
        self.addLink(h1, s1)
        self.addLink(h2, s1)
        self.addLink(h3, s1)
        self.addLink(h4, s1)


def run():
    """Create and run network"""
    setLogLevel('info')
    
    topo = DynamicHostBlockingTopo()
    
    # Create network with remote controller
    net = Mininet(
        topo=topo,
        controller=lambda name: RemoteController(name, ip='127.0.0.1', port=6633),
        switch=OVSSwitch,
        autoSetMacs=True
    )
    
    net.start()
    
    print("\n" + "="*60)
    print("Dynamic Host Blocking System - Network Started")
    print("="*60)
    print("Hosts:", [h.name for h in net.hosts])
    print("Switches:", [s.name for s in net.switches])
    print("Controller: 127.0.0.1:6633")
    print("\nTip: Use 'h1 ping -f h2' to trigger blocking")
    print("     Use 'sh ovs-ofctl -O OpenFlow10 dump-flows s1' to view rules")
    print("="*60 + "\n")
    
    net.interact()
    net.stop()


if __name__ == '__main__':
    run()
