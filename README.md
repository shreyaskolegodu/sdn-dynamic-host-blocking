# Dynamic Host Blocking System - README

## Problem Statement

An SDN-based solution that dynamically blocks hosts based on suspicious traffic behavior:

- **Detect** suspicious activity (high packet rate from a single source)
- **Block** offending host by installing OpenFlow DROP rules automatically
- **Log** all blocking events for audit trail
- **Recover** by expiring rules after configured timeout

## Objective

Demonstrate SDN fundamentals using Mininet + POX:

- Controller-switch interaction via OpenFlow
- Dynamic flow rule installation based on packet analysis
- Real-time traffic monitoring and response

---

## Architecture

```
┌──────────────────────────────────────┐
│      POX Controller (127.0.0.1:6633) │  ← Handles PacketIn events
│      - Monitors packet rates          │  ← Detects suspicious sources
│      - Installs DROP rules            │  ← Blocks attacking host
│      - Logs all events                │
└────────────┬─────────────────────────┘
             │ OpenFlow 1.0
             │
┌────────────┴─────────────────────────┐
│  OVS Switch (s1)                      │
│  ┌─────────────────────────────────┐ │
│  │  Flow Table:                    │ │
│  │  - Normal forwarding rules      │ │
│  │  - HIGH PRIORITY DROP rule      │ │  ← Blocking rule
│  └─────────────────────────────────┘ │
└──────┬────┬────┬────┬────────────────┘
       │    │    │    │
   (h1)(h2)(h3)(h4)   Network
```

---

## Setup & Execution

### Requirements

- Ubuntu 22.04 (tested)
- Mininet (installed)
- Open vSwitch (installed)
- POX controller (cloned and available at ~/pox)
- Python 3 (any version 3.6+)

### Installation

1. Install Mininet and OVS:

```bash
sudo apt update
sudo apt install mininet openvswitch-switch tcpdump -y
```

2. Clone POX (if not already done):

```bash
cd ~
git clone https://github.com/noxrepo/pox.git
cd pox
```

3. Copy controller file:

```bash
cp ~/your-project/controller/dynamic_block.py ~/pox/pox/ext/
```

### Execution Steps

**Terminal 1 - Start POX Controller:**

```bash
cd ~/pox
./pox.py log.level --DEBUG openflow.of_01 ext.dynamic_block
```

Expected output:

```
INFO:dynamic_block:[INIT] Controller started on switch 1
INFO:dynamic_block:[READY] Dynamic Host Blocker ready. Waiting for switches...
... (waiting for switch connection)
```

**Terminal 2 - Start Mininet (after POX is ready):**

```bash
sudo mn --topo single,4 \
  --controller remote,ip=127.0.0.1,port=6633 \
  --switch ovsk,protocols=OpenFlow10,failMode=secure \
  --mac
```

Expected output:

```
*** Creating network
*** Adding controller
*** Adding hosts: h1 h2 h3 h4
*** Adding switches: s1
*** Starting 1 switches
s1 ...
*** Starting CLI:
mininet>
```

---

## Test Scenarios

### Scenario 1: Allowed Traffic (Normal vs Blocked)

**Step 1 - Baseline connectivity (all hosts can reach all):**

```
mininet> pingall
*** Results: 0% dropped (12/12 received)
```

**Step 2 - Normal traffic between unaffected hosts:**

```
mininet> h2 ping -c 4 h3
PING 10.0.0.3 (10.0.0.3) 56(84) bytes of data.
64 bytes from 10.0.0.3: icmp_seq=1 ttl=64 time=2.06 ms
...
4 packets transmitted, 4 received, 0% packet loss
```

**Step 3 - Trigger attack (high packet rate from h1):**

```
mininet> h1 ping -f h2
PING 10.0.0.2 (10.0.0.2) 56(84) bytes of data.
.............
[After ~10 seconds, Ctrl+C]
```

**Expected in POX Terminal:**

```
INFO:dynamic_block:[DETECT] Host 10.0.0.1: 60 packets in last 10 seconds
...
WARNING:dynamic_block:[BLOCKED] Host 10.0.0.1 blocked for 30s (exceeded 50 packets in 10s)
```

**Step 4 - Verify h1 is blocked (0% success):**

```
mininet> h1 ping -c 4 h2
PING 10.0.0.2 (10.0.0.2) 56(84) bytes of data.
^C
4 packets transmitted, 0 received, 100% packet loss
```

**Step 5 - View DROP rule in switch:**

```
mininet> sh ovs-ofctl -O OpenFlow10 dump-flows s1
cookie=0x0, duration=15s, table=0, n_packets=0, n_bytes=0,
hard_timeout=30, priority=100, ip, nw_src=10.0.0.1, actions=drop
```

---

### Scenario 2: Normal vs Failure/Recovery

**Step 1 - Verify unaffected pair still works during block:**

```
mininet> h2 ping -c 4 h3
4 packets transmitted, 4 received, 0% packet loss
```

**Step 2 - Wait for rule timeout (hard_timeout=30 seconds):**

```
mininet> sh sleep 35
```

**Step 3 - After timeout, verify h1 works again:**

```
mininet> h1 ping -c 4 h2
PING 10.0.0.2 (10.0.0.2) 56(84) bytes of data.
64 bytes from 10.0.0.2: icmp_seq=1 ttl=64 time=2.20 ms
...
4 packets transmitted, 4 received, 0% packet loss
```

**Step 4 - Verify DROP rule is removed:**

```
mininet> sh ovs-ofctl -O OpenFlow10 dump-flows s1
[No drop rule for nw_src=10.0.0.1 anymore]
```

---

## Expected Output Summary

| Step             | Command                       | Result            | Marks             |
| ---------------- | ----------------------------- | ----------------- | ----------------- |
| Baseline         | `pingall`                     | 0% loss           | Setup ✓           |
| Normal traffic   | `h2 ping -c 4 h3`             | 100% success      | Forwarding ✓      |
| Attack triggered | `h1 ping -f h2` (10s)         | Increasing loss   | Detection ✓       |
| Blocked          | `h1 ping -c 4 h2`             | 100% loss         | Blocking ✓        |
| Rule visible     | `dump-flows`                  | DROP rule present | Flow install ✓    |
| Unblocked works  | `h2 ping -c 4 h3`             | 100% success      | Selective block ✓ |
| Recovery         | `h1 ping -c 4 h2` (after 30s) | 100% success      | Unblock ✓         |

---

## Verification & Proof Collection

### 1. Flow Table Before Block

```bash
mininet> sh ovs-ofctl -O OpenFlow10 dump-flows s1
```

(Capture screenshot or save output)

### 2. Flow Table After Block

```bash
mininet> sh ovs-ofctl -O OpenFlow10 dump-flows s1
```

(Should show DROP rule with priority=100)

### 3. Controller Logs

```bash
tail -f /tmp/dynamic_host_blocking.log
```

(Shows [BLOCKED] messages with timestamps)

### 4. Ping Results

```bash
mininet> h1 ping -c 4 h2
```

(Before block: 0% loss, After block: 100% loss)

### 5. Wireshark (Optional - Advanced)

```bash
sudo tcpdump -i s1-eth3 -w capture.pcap icmp
```

(Shows dropped ICMP packets after rule installed)

---

## Controller Logic Explanation

### Key Components:

**1. Packet Monitoring**

- Controller receives every PacketIn for unknown flows
- Extracts source IP from IPv4 header
- Maintains sliding window of packet timestamps per source

**2. Detection**

- Counts packets per source in 10-second window
- If count > THRESHOLD (50 packets):
  - Host marked as suspicious
  - Block is triggered immediately

**3. Blocking**

- OpenFlow FlowMod message created:
  - Priority: 100 (high, matches before normal rules)
  - Match: IPv4 source address of attacker
  - Action: DROP (empty action list)
  - Timeout: 30 seconds (automatic expiry)
- Rule installed on switch dataplane
- Subsequent packets from attacker match this rule and are dropped

**4. Recovery**

- After hard_timeout expires, OVS deletes the rule
- Source IP removed from blocked_hosts set
- Normal forwarding resumes

---

## Configuration Parameters

| Parameter      | Value | Meaning                                     |
| -------------- | ----- | ------------------------------------------- |
| THRESHOLD      | 50    | Packets per window to trigger block         |
| TIME_WINDOW    | 10    | Sliding window size (seconds)               |
| BLOCK_DURATION | 30    | How long DROP rule stays active             |
| Priority       | 100   | Flow rule priority (higher = matched first) |

**To adjust sensitivity:**

- Lower THRESHOLD for stricter blocking (e.g., 20)
- Raise THRESHOLD for lenient blocking (e.g., 100)
- Increase BLOCK_DURATION for longer blocks (e.g., 60)

---

## Troubleshooting

### Q: No blocking happens

**A:**

- Ensure `failMode=secure` is set in Mininet command
- Verify POX logs show "[INIT]" and "[READY]" messages
- Check if switch actually connects: `INFO:dynamic_block:[CONNECT]`

### Q: Controller disconnects

**A:**

- POX requires Python 3.6-3.9 (3.12 may have issues)
- Install Python 3.9 if available
- Ensure port 6633 is not in use: `lsof -i :6633`

### Q: Flow table is empty

**A:**

- Flows auto-timeout after idle_timeout
- Generate continuous traffic to keep flows: `h1 ping -f h2`
- Or use `dump-flows --no-stats` to see all rules

### Q: Blocking triggers too early/late

**A:**

- Edit THRESHOLD and TIME_WINDOW in controller
- Restart POX and Mininet for changes to take effect

---

## References

1. **Mininet Documentation:** https://mininet.org/overview/
2. **POX Controller:** https://github.com/noxrepo/pox
3. **OpenFlow Specification:** https://opennetworking.org/
4. **OVS Manual:** https://docs.openvswitch.org/
5. **Reference Implementation:** https://github.com/NAVEEN4516/dynamic-host-blocker

---

## Files Structure

```
sdn-dynamic-host-blocking/
├── controller/
│   └── dynamic_block.py          # POX controller app
├── topology/
│   └── custom_topo.py            # Custom Mininet topology (optional)
├── scripts/
│   ├── startup.sh                # Quick start guide
│   └── test_scenarios.sh          # Test sequence
├── docs/
│   └── [Screenshots/Logs here]
└── README.md                      # This file
```

---

## Demo Checklist (for Viva)

- [ ] POX controller starts without errors
- [ ] Mininet connects and shows all hosts
- [ ] Baseline pingall shows 0% loss
- [ ] Normal traffic works (h2 ↔ h3)
- [ ] Attack from h1 triggers detection logs in POX
- [ ] Drop rule installed with correct priority and match
- [ ] Blocked host (h1) gets 100% loss
- [ ] Unaffected pair (h2 ↔ h3) still works during block
- [ ] After 30s timeout, h1 can ping h2 again
- [ ] DROP rule disappears after timeout
- [ ] All events logged to /tmp/dynamic_host_blocking.log

---

**Student:** [Your Name]  
**Roll:** [Your Roll Number]  
**Date:** [Submission Date]  
**Submitted to:** [Instructor Name]
