#!/bin/bash
# Quick test script for Dynamic Host Blocking System

echo "================================"
echo "Dynamic Host Blocking System Test"
echo "================================"

# Scenario 1: Baseline - All hosts can communicate
echo -e "\n[TEST 1] Baseline connectivity"
echo "Running: pingall"
mininet> pingall

# Scenario 2: Normal traffic allowed
echo -e "\n[TEST 2] Normal traffic - h2 to h3"
echo "Running: h2 ping -c 4 h3"
mininet> h2 ping -c 4 h3

# Scenario 3: Trigger attack from h1
echo -e "\n[TEST 3] Attack traffic - h1 flood ping h2"
echo "Running: h1 ping -f h2 (let it run ~10 seconds)"
echo "(After 10s, press Ctrl+C)"
mininet> h1 ping -f h2

# Scenario 4: Verify h1 is blocked
echo -e "\n[TEST 4] Verify blocking - h1 ping h2 (should fail)"
echo "Running: h1 ping -c 4 h2"
mininet> h1 ping -c 4 h2

# Scenario 5: Check OpenFlow rules
echo -e "\n[TEST 5] Verify DROP rule installed"
echo "Running: sh ovs-ofctl -O OpenFlow10 dump-flows s1"
mininet> sh ovs-ofctl -O OpenFlow10 dump-flows s1

# Scenario 6: Verify unblocked host pair still works
echo -e "\n[TEST 6] Unblocked pair still works - h2 to h3"
echo "Running: h2 ping -c 4 h3"
mininet> h2 ping -c 4 h3

# Scenario 7: Wait for timeout and recovery
echo -e "\n[TEST 7] Wait 30+ seconds for rule timeout..."
echo "Running: sleep 35"
mininet> sh sleep 35

echo -e "\n[TEST 8] After timeout - h1 can ping h2 again"
echo "Running: h1 ping -c 4 h2"
mininet> h1 ping -c 4 h2

# Check logs
echo -e "\n[LOGS] Controller blocking events"
echo "Running: cat /tmp/dynamic_host_blocking.log"
mininet> sh cat /tmp/dynamic_host_blocking.log
