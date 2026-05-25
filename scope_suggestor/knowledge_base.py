"""Automotive pentest knowledge base.

Two things live here:

1. VOCABULARIES  -> the selectable options shown in the intake form.
2. RULE CATALOGS -> mapping from an input value to the ScopeItem(s) it should
   pull into the recommended scope.

The catalogs are intentionally plain Python data so they are easy to read,
diff, review, and extend. Each `ScopeItem` carries its rationale, the standards
it maps to, suggested tooling, and a default risk rating.

Standards referenced:
  ISO/SAE 21434  - Road vehicles, cybersecurity engineering
  UNECE R155     - Cyber Security Management System (CSMS) / type approval
  UNECE R156     - Software Update Management System (SUMS)
  ISO 24089      - Software update engineering
  ISO 15118      - Vehicle-to-grid communication (EV charging)
  ISO 14229      - Unified Diagnostic Services (UDS)
  ISO 13400      - Diagnostics over IP (DoIP)
  Auto-ISAC      - Automotive ISAC best-practice guides
"""

from __future__ import annotations

from typing import Dict, List

from .models import Risk, ScopeItem


def _si(key: str, category: str, title: str, objective: str, tests: List[str],
        rationale: str, refs: List[str], tools: List[str], risk: Risk,
        notes: str = "") -> ScopeItem:
    return ScopeItem(
        key=key, category=category, title=title, objective=objective,
        recommended_tests=tests, rationale=rationale, standard_refs=refs,
        suggested_tools=tools, risk=risk, notes=notes,
    )


# --------------------------------------------------------------------------- #
# Vocabularies (drive the intake form; keep values stable, they are KB keys)  #
# --------------------------------------------------------------------------- #

COMPONENT_TYPES = [
    "Telematics Control Unit (TCU)",
    "In-Vehicle Infotainment / Head Unit (IVI)",
    "Central Gateway / Domain Controller",
    "Body Control Module (BCM)",
    "ADAS / Autonomous Driving ECU",
    "Instrument Cluster",
    "Battery Management System (BMS)",
    "On-Board Charger / EV charging ECU",
    "Keyless Entry / Immobilizer (RKE/PKE)",
    "V2X Module",
    "Generic ECU",
    "Whole Vehicle",
]

EXTERNAL_INTERFACES = [
    "OBD-II Diagnostic Port",
    "USB",
    "SD Card / Removable Media",
    "Cellular (4G/5G)",
    "Wi-Fi",
    "Bluetooth / BLE",
    "NFC / Digital Key",
    "GNSS / GPS",
    "RKE/PKE RF (315/433/868 MHz)",
    "UWB (Digital Key)",
    "TPMS RF Receiver",
    "AM/FM/DAB Broadcast Receiver",
    "EV Charging Connector (CCS/Type2)",
    "Ethernet (service/diagnostic)",
    "Camera / Sensor inputs",
]

IN_VEHICLE_NETWORKS = [
    "CAN",
    "CAN-FD",
    "LIN",
    "FlexRay",
    "Automotive Ethernet (100/1000BASE-T1)",
    "MOST (legacy)",
]

PROTOCOLS = [
    "UDS (ISO 14229)",
    "OBD-II (SAE J1979)",
    "DoIP (ISO 13400)",
    "SOME/IP",
    "XCP/CCP (calibration)",
    "ISO 15118 (EV charging / Plug & Charge)",
    "V2X (C-V2X / DSRC)",
    "MQTT / AMQP (backend)",
    "TLS / HTTPS (backend)",
]

DEBUG_INTERFACES = [
    "JTAG",
    "SWD",
    "UART / Serial Console",
    "Trace Port (ETM/ITM)",
    "Bootloader / Flash Programming",
    "Exposed Test Points",
]

SOFTWARE_PLATFORMS = [
    "AUTOSAR Classic",
    "AUTOSAR Adaptive",
    "Android Automotive OS (AAOS)",
    "Embedded Linux",
    "QNX",
    "FreeRTOS / other RTOS",
    "Hypervisor / Virtualization",
]

SECURITY_MECHANISMS = [
    "Secure Boot / Chain of Trust",
    "HSM / SHE (hardware security module)",
    "SecOC (Secure Onboard Communication)",
    "UDS Security Access (0x27) / Authentication (0x29)",
    "Immobilizer",
    "Gateway Firewall / IDS",
    "Message/Firmware Signing",
    "Disk / Flash Encryption",
]

BACKEND_COMPONENTS = [
    "OTA Update Server",
    "Telematics / Connected-Car Cloud",
    "Mobile Companion App",
    "Web Portal / Dealer Tools",
    "Digital Key Cloud",
    "EV Charging Network Backend",
    "REST/GraphQL APIs",
]

TEST_ENVIRONMENTS = [
    "Component on bench",
    "HIL (Hardware-in-the-Loop) rig",
    "Full vehicle",
    "Backend/cloud (remote)",
]

ASSETS = [
    "Source code",
    "Firmware images",
    "Schematics / board files",
    "Architecture / design docs",
    "TARA / threat model",
    "Sample hardware units",
    "Diagnostic specifications (ODX/CDD)",
    "API documentation",
    "Test credentials / keys",
]

COMPLIANCE_TARGETS = [
    "ISO/SAE 21434",
    "UNECE R155 (CSMS)",
    "UNECE R156 (SUMS)",
    "ISO 24089",
    "ISO 15118",
    "Auto-ISAC best practices",
]

ACCESS_LEVELS = ["Black box", "Grey box", "White box"]


# --------------------------------------------------------------------------- #
# Baseline items (always included, regardless of inputs)                      #
# --------------------------------------------------------------------------- #

BASELINE_ITEMS: List[ScopeItem] = [
    _si(
        "baseline-tara-review", "Governance & Documentation",
        "Threat model / TARA review",
        "Confirm the supplier's Threat Analysis and Risk Assessment covers the "
        "declared attack surface and that identified risks have corresponding tests.",
        ["Review TARA against actual interfaces and assets",
         "Verify each high/critical risk maps to a planned test",
         "Check damage scenarios and attack feasibility ratings are justified"],
        "ISO/SAE 21434 requires a risk-driven scope. Reviewing the TARA first "
        "ensures the pentest targets the items that actually carry risk.",
        ["ISO/SAE 21434", "UNECE R155 (CSMS)"],
        ["Manual review", "Attack tree tooling"],
        Risk.HIGH,
    ),
    _si(
        "baseline-attack-surface", "Governance & Documentation",
        "Attack-surface enumeration & validation",
        "Independently enumerate the real attack surface and compare it to the "
        "supplier's declared interfaces.",
        ["Physical inspection / teardown of interfaces and connectors",
         "Confirm no undocumented interfaces (extra ports, headers, radios)",
         "Reconcile declared vs. observed attack surface"],
        "Suppliers frequently under-declare interfaces. An independent enumeration "
        "prevents blind spots in the agreed scope.",
        ["ISO/SAE 21434"],
        ["Visual teardown", "FCC ID lookup", "PCB inspection"],
        Risk.HIGH,
    ),
]


# --------------------------------------------------------------------------- #
# External interface rules                                                     #
# --------------------------------------------------------------------------- #

INTERFACE_RULES: Dict[str, List[ScopeItem]] = {
    "OBD-II Diagnostic Port": [
        _si("if-obd", "Diagnostics & Access Control",
            "OBD-II diagnostic access testing",
            "Assess what an attacker can reach and do through the OBD-II port.",
            ["Enumerate reachable ECUs and services via the port",
             "Test for gateway segmentation between OBD-II and critical buses",
             "Attempt unauthorized diagnostic sessions and routines"],
            "OBD-II is a mandated, physically accessible entry point that often "
            "bridges to internal buses; weak segmentation is a recurring finding.",
            ["ISO 14229", "ISO/SAE 21434"],
            ["CANoe", "SavvyCAN", "caringcaribou", "Custom OBD adapters"],
            Risk.HIGH),
    ],
    "USB": [
        _si("if-usb", "Wired / Media Interfaces",
            "USB attack-surface testing",
            "Evaluate code that parses USB-supplied data (media, updates, devices).",
            ["Malformed media/file fuzzing (codecs, metadata parsers)",
             "USB device-class / enumeration abuse (HID, mass storage, gadget)",
             "Update-via-USB integrity and authentication checks",
             "Filesystem / autorun handling"],
            "USB is a direct, physically accessible path into the head unit; media "
            "parsers and update handlers are common memory-safety hotspots.",
            ["ISO/SAE 21434"],
            ["Facedancer", "umap2", "AFL/libFuzzer", "Custom USB gadgets"],
            Risk.HIGH),
    ],
    "SD Card / Removable Media": [
        _si("if-sd", "Wired / Media Interfaces",
            "Removable-media parsing & update testing",
            "Test handling of attacker-controlled removable media.",
            ["Malformed filesystem / media file fuzzing",
             "Map/update package loading from SD card",
             "Path traversal and signature checks on loaded content"],
            "Removable media is an offline, low-skill delivery vector for malicious "
            "files and update packages.",
            ["ISO/SAE 21434"],
            ["AFL/libFuzzer", "Custom crafted images"],
            Risk.MEDIUM),
    ],
    "Cellular (4G/5G)": [
        _si("if-cellular", "Wireless Interfaces",
            "Cellular / baseband & remote exposure testing",
            "Assess the remote attack surface exposed over the cellular link.",
            ["Identify network services reachable over the cellular APN",
             "SMS / control-channel handling and provisioning abuse",
             "Baseband and modem AT-command interface review",
             "Pivot path from TCU modem to internal vehicle networks"],
            "Cellular is the primary *remote* (scalable) attack vector; a flaw here "
            "can affect a whole fleet without physical access.",
            ["ISO/SAE 21434", "UNECE R155 (CSMS)"],
            ["Software-defined radio", "srsRAN / Open5GS test cell", "Network scanners"],
            Risk.CRITICAL),
    ],
    "Wi-Fi": [
        _si("if-wifi", "Wireless Interfaces",
            "Wi-Fi (hotspot / client) testing",
            "Test Wi-Fi authentication, isolation, and exposed services.",
            ["Authentication / WPA configuration and key handling",
             "Rogue AP and client-side (evil-twin) attacks",
             "Network service exposure on the Wi-Fi interface",
             "Isolation between Wi-Fi clients and vehicle networks"],
            "Wi-Fi offers proximity-based access; weak isolation enables lateral "
            "movement toward safety-relevant buses.",
            ["ISO/SAE 21434"],
            ["aircrack-ng", "hostapd", "nmap", "Wireshark"],
            Risk.HIGH),
    ],
    "Bluetooth / BLE": [
        _si("if-bt", "Wireless Interfaces",
            "Bluetooth / BLE security testing",
            "Test pairing, bonding, and BLE service exposure.",
            ["Pairing / bonding security (Just Works, MITM resistance)",
             "GATT service enumeration and unauthorized access",
             "Replay and relay against BLE-based features",
             "Key extraction and re-pairing abuse"],
            "BLE is commonly used for phone-as-key and connectivity; weak pairing "
            "and exposed GATT characteristics are frequent findings.",
            ["ISO/SAE 21434"],
            ["nRF Sniffer", "Ubertooth", "gatttool / bleak", "BtleJack"],
            Risk.HIGH),
    ],
    "NFC / Digital Key": [
        _si("if-nfc", "Wireless Interfaces",
            "NFC / digital key testing",
            "Assess NFC-based access and credential handling.",
            ["Relay and replay against NFC unlock/start",
             "Credential provisioning and revocation flows",
             "Cloning / emulation resistance"],
            "NFC digital keys protect vehicle access; relay and provisioning flaws "
            "directly enable theft.",
            ["ISO/SAE 21434"],
            ["Proxmark3", "ChameleonMini", "Custom NFC tooling"],
            Risk.HIGH),
    ],
    "GNSS / GPS": [
        _si("if-gnss", "Wireless Interfaces",
            "GNSS spoofing / jamming resilience",
            "Evaluate dependence on, and validation of, position/time data.",
            ["GNSS spoofing and its effect on dependent functions",
             "Jamming/loss-of-signal handling",
             "Plausibility checks on position and time"],
            "Spoofed position/time can mislead telematics, geofencing, and "
            "time-based security; safety functions must degrade gracefully.",
            ["ISO/SAE 21434"],
            ["GNSS simulator / SDR", "gps-sdr-sim"],
            Risk.MEDIUM),
    ],
    "RKE/PKE RF (315/433/868 MHz)": [
        _si("if-rke", "Wireless Interfaces",
            "Remote/Passive keyless entry RF testing",
            "Test keyless entry and start against RF attacks.",
            ["Rolling-code replay and RollJam-style attacks",
             "Relay attacks against passive entry/start",
             "Capture/replay of unlock and start commands"],
            "Relay and replay attacks against keyless systems are a leading vector "
            "for real-world vehicle theft.",
            ["ISO/SAE 21434"],
            ["HackRF / SDR", "RFcat / YARD Stick One", "Custom relay rig"],
            Risk.HIGH),
    ],
    "UWB (Digital Key)": [
        _si("if-uwb", "Wireless Interfaces",
            "UWB digital-key distance-bounding testing",
            "Validate UWB ranging used to defeat relay attacks.",
            ["Distance-bounding / ranging integrity",
             "Relay resistance with UWB enabled",
             "Fallback behavior to BLE/NFC"],
            "UWB is marketed as relay-proof; the ranging integrity and the fallback "
            "paths both need validation.",
            ["ISO/SAE 21434"],
            ["UWB test equipment", "SDR"],
            Risk.MEDIUM),
    ],
    "TPMS RF Receiver": [
        _si("if-tpms", "Wireless Interfaces",
            "TPMS RF input testing",
            "Test handling of spoofed tire-pressure sensor data.",
            ["Spoofed TPMS packet injection",
             "Sensor ID tracking / privacy implications",
             "Downstream handling of implausible values"],
            "TPMS is an always-on RF receiver; malformed/spoofed input is an easy "
            "remote input to fuzz.",
            ["ISO/SAE 21434"],
            ["HackRF / SDR", "rtl_433"],
            Risk.LOW),
    ],
    "AM/FM/DAB Broadcast Receiver": [
        _si("if-broadcast", "Wireless Interfaces",
            "Broadcast (RDS/DAB/TMC) input testing",
            "Fuzz broadcast-delivered data parsed by the head unit.",
            ["Malformed RDS / DAB / TMC payload fuzzing",
             "Image/EPG metadata parser robustness"],
            "Broadcast input reaches every receiver simultaneously and parses "
            "untrusted data with no authentication.",
            ["ISO/SAE 21434"],
            ["SDR broadcast transmitter (lab only)", "Fuzzing harness"],
            Risk.MEDIUM),
    ],
    "EV Charging Connector (CCS/Type2)": [
        _si("if-evcharge", "EV Charging",
            "EV charging interface (PLC) testing",
            "Assess the powerline-communication charging interface.",
            ["PLC (HomePlug Green PHY) link sniffing and injection",
             "Charging session manipulation / denial",
             "Transition into ISO 15118 application-layer tests"],
            "The charging connector is a physical data interface to external, "
            "untrusted infrastructure (chargers).",
            ["ISO 15118", "ISO/SAE 21434"],
            ["PLC analyzer", "Codico/dPLC tooling", "EV charging test station"],
            Risk.HIGH),
    ],
    "Ethernet (service/diagnostic)": [
        _si("if-eth", "Wired / Media Interfaces",
            "Service/diagnostic Ethernet testing",
            "Test exposed Ethernet services and access controls.",
            ["Port/service enumeration on diagnostic Ethernet",
             "DoIP exposure and access control (if present)",
             "Authentication on service interfaces"],
            "Service Ethernet ports often expose powerful diagnostic/flashing "
            "capabilities intended for the factory or workshop.",
            ["ISO 13400", "ISO/SAE 21434"],
            ["nmap", "Wireshark", "DoIP client"],
            Risk.HIGH),
    ],
    "Camera / Sensor inputs": [
        _si("if-sensor", "Sensors & Perception",
            "Sensor / perception input integrity",
            "Assess robustness of perception inputs to manipulation.",
            ["Sensor spoofing / blinding feasibility (in scope only if agreed)",
             "Input validation and plausibility on sensor data",
             "Failure handling on lost/implausible sensor input"],
            "For ADAS, manipulated perception input can have safety impact; scope "
            "carefully with safety stakeholders.",
            ["ISO/SAE 21434"],
            ["Lab signal generators", "Optical/RF test gear"],
            Risk.MEDIUM,
            "Coordinate closely with functional-safety; some tests require a "
            "controlled track and are out of scope for bench testing."),
    ],
}


# --------------------------------------------------------------------------- #
# In-vehicle network rules                                                     #
# --------------------------------------------------------------------------- #

NETWORK_RULES: Dict[str, List[ScopeItem]] = {
    "CAN": [
        _si("net-can", "In-Vehicle Networks",
            "CAN bus security testing",
            "Test the CAN network for injection, replay, and denial of service.",
            ["Arbitrary frame injection and ECU response analysis",
             "Replay of captured safety/comfort messages",
             "Bus flooding / dominant-state denial of service",
             "Diagnostic-vs-functional message segregation"],
            "CAN has no native authentication; injection and replay are baseline "
            "tests for any CAN-connected ECU.",
            ["ISO/SAE 21434"],
            ["CANoe / CANalyzer", "SavvyCAN", "caringcaribou", "can-utils"],
            Risk.HIGH),
    ],
    "CAN-FD": [
        _si("net-canfd", "In-Vehicle Networks",
            "CAN-FD security testing",
            "Test CAN-FD framing, injection, and (if present) authentication.",
            ["Frame injection and replay on CAN-FD",
             "Interaction with SecOC (if claimed)",
             "Bus denial of service"],
            "CAN-FD shares CAN's lack of inherent authentication; larger payloads "
            "change fuzzing and SecOC considerations.",
            ["ISO/SAE 21434"],
            ["CANoe", "can-utils (canfd)", "SavvyCAN"],
            Risk.HIGH),
    ],
    "LIN": [
        _si("net-lin", "In-Vehicle Networks",
            "LIN bus testing",
            "Assess LIN sub-bus injection and master/slave behavior.",
            ["Frame injection on LIN sub-buses",
             "Schedule-table and master spoofing"],
            "LIN controls comfort/body functions and is unauthenticated; relevant "
            "where a tested ECU acts as LIN master.",
            ["ISO/SAE 21434"],
            ["LIN bus tooling", "CANoe (LIN)"],
            Risk.LOW),
    ],
    "FlexRay": [
        _si("net-flexray", "In-Vehicle Networks",
            "FlexRay testing",
            "Assess FlexRay timing, injection, and segmentation.",
            ["Frame injection within the TDMA schedule",
             "Effect on time-critical functions"],
            "FlexRay carries time-critical (often chassis/powertrain) data; testing "
            "must respect its TDMA scheduling.",
            ["ISO/SAE 21434"],
            ["FlexRay analyzer", "CANoe (FlexRay)"],
            Risk.MEDIUM),
    ],
    "Automotive Ethernet (100/1000BASE-T1)": [
        _si("net-autoeth", "In-Vehicle Networks",
            "Automotive Ethernet & SOME/IP segmentation testing",
            "Test the Ethernet backbone for service exposure and segmentation.",
            ["Service discovery (SOME/IP-SD) enumeration and abuse",
             "VLAN / domain segmentation and firewall rules",
             "Spoofing / injection of service traffic",
             "Time-sync (gPTP) manipulation effects"],
            "Automotive Ethernet is the high-bandwidth backbone linking domains; "
            "weak segmentation enables broad lateral movement.",
            ["ISO/SAE 21434"],
            ["Wireshark", "Scapy", "vsomeip tools", "nmap"],
            Risk.HIGH),
    ],
    "MOST (legacy)": [
        _si("net-most", "In-Vehicle Networks",
            "MOST bus testing (legacy)",
            "Assess legacy MOST infotainment ring where present.",
            ["Ring access and frame injection",
             "Control-message manipulation"],
            "Legacy MOST may still appear in older infotainment domains.",
            ["ISO/SAE 21434"],
            ["MOST analyzer"],
            Risk.LOW),
    ],
}


# --------------------------------------------------------------------------- #
# Protocol rules                                                               #
# --------------------------------------------------------------------------- #

PROTOCOL_RULES: Dict[str, List[ScopeItem]] = {
    "UDS (ISO 14229)": [
        _si("proto-uds", "Diagnostics & Access Control",
            "UDS diagnostic services testing",
            "Test diagnostic services for unauthorized or dangerous access.",
            ["Enumerate supported services and sub-functions",
             "Security Access (0x27) seed/key strength and brute-force resistance",
             "Authenticated routines, memory read/write (0x23/0x3D), reset (0x11)",
             "RequestDownload/Upload (0x34/0x35) abuse and firmware extraction",
             "Session and state-machine bypass"],
            "UDS exposes the most powerful capabilities of an ECU (flashing, memory "
            "access, actuator control); weak Security Access is a common critical.",
            ["ISO 14229", "ISO/SAE 21434"],
            ["CANoe", "caringcaribou (uds)", "udsoncan", "Custom seed/key tooling"],
            Risk.CRITICAL),
    ],
    "OBD-II (SAE J1979)": [
        _si("proto-obd2", "Diagnostics & Access Control",
            "OBD-II service testing",
            "Assess emissions/diagnostic services reachable via OBD.",
            ["Enumerate standardized OBD modes/PIDs",
             "Check for manufacturer services exposed without protection"],
            "OBD services are standardized and reachable by any tool; the risk is "
            "manufacturer extensions hidden behind them.",
            ["ISO 14229"],
            ["ELM327-class adapters", "python-OBD", "caringcaribou"],
            Risk.MEDIUM),
    ],
    "DoIP (ISO 13400)": [
        _si("proto-doip", "Diagnostics & Access Control",
            "Diagnostics-over-IP (DoIP) testing",
            "Test DoIP entity discovery, routing, and access control.",
            ["DoIP vehicle/entity announcement and discovery abuse",
             "Routing activation and authentication",
             "UDS-over-DoIP access control and segmentation"],
            "DoIP exposes UDS over IP networks, dramatically widening reach if "
            "access control or segmentation is weak.",
            ["ISO 13400", "ISO 14229", "ISO/SAE 21434"],
            ["doipclient", "Wireshark", "Custom DoIP tooling"],
            Risk.HIGH),
    ],
    "SOME/IP": [
        _si("proto-someip", "In-Vehicle Networks",
            "SOME/IP service testing",
            "Assess SOME/IP service discovery and method access control.",
            ["Service discovery enumeration",
             "Unauthorized method invocation / event subscription",
             "Input validation on service methods"],
            "SOME/IP middleware often lacks per-method authorization, exposing "
            "powerful functions to anything on the backbone.",
            ["ISO/SAE 21434"],
            ["vsomeip tools", "Scapy", "Wireshark"],
            Risk.HIGH),
    ],
    "XCP/CCP (calibration)": [
        _si("proto-xcp", "Diagnostics & Access Control",
            "XCP/CCP calibration interface testing",
            "Check whether calibration/measurement access is exposed in the field.",
            ["Presence of XCP/CCP in production builds",
             "Memory read/write via calibration protocol",
             "Seed/key protection on calibration access"],
            "Calibration protocols grant direct memory access and are sometimes "
            "left enabled in production, bypassing other controls.",
            ["ISO/SAE 21434"],
            ["XCP master tooling", "CANape", "Custom XCP client"],
            Risk.HIGH),
    ],
    "ISO 15118 (EV charging / Plug & Charge)": [
        _si("proto-iso15118", "EV Charging",
            "ISO 15118 Plug & Charge testing",
            "Test the EV-to-charger communication and PnC credential handling.",
            ["TLS configuration on the V2G link",
             "Contract certificate (PnC) handling and validation",
             "Session manipulation, billing fraud, and authorization bypass",
             "Downgrade to insecure (EIM) mode"],
            "ISO 15118 handles authentication and billing between vehicle and "
            "charger; certificate and TLS flaws enable fraud and impersonation.",
            ["ISO 15118", "ISO/SAE 21434"],
            ["RISE-V2G / test stack", "EV charging test station", "Wireshark"],
            Risk.HIGH),
    ],
    "V2X (C-V2X / DSRC)": [
        _si("proto-v2x", "Wireless Interfaces",
            "V2X message security testing",
            "Assess V2X message authentication and misbehavior handling.",
            ["Message signing / SCMS certificate validation",
             "Replay and spoofed-message injection",
             "Misbehavior detection and plausibility checks"],
            "V2X messages influence safety decisions; signature validation and "
            "misbehavior detection are essential.",
            ["ISO/SAE 21434"],
            ["V2X test equipment", "SDR", "Custom message tooling"],
            Risk.MEDIUM),
    ],
    "MQTT / AMQP (backend)": [
        _si("proto-mqtt", "Backend & Cloud",
            "Backend messaging (MQTT/AMQP) testing",
            "Test the device-to-cloud messaging channel.",
            ["Authentication and per-device authorization (topic ACLs)",
             "TLS configuration and certificate validation",
             "Cross-tenant / cross-vehicle message access"],
            "Shared messaging brokers with weak topic authorization allow one "
            "vehicle/account to affect others.",
            ["ISO/SAE 21434", "UNECE R155 (CSMS)"],
            ["mosquitto clients", "Burp Suite", "Custom MQTT client"],
            Risk.HIGH),
    ],
    "TLS / HTTPS (backend)": [
        _si("proto-tls", "Backend & Cloud",
            "Transport security & certificate validation",
            "Verify transport security and pinning on connected channels.",
            ["TLS version/cipher configuration",
             "Server and (mutual) client certificate validation",
             "Certificate pinning and MITM resistance on the device"],
            "A device that fails to validate certificates lets an attacker MITM all "
            "backend communication, including updates and commands.",
            ["ISO/SAE 21434"],
            ["Burp Suite", "mitmproxy", "testssl.sh"],
            Risk.HIGH),
    ],
}


# --------------------------------------------------------------------------- #
# Debug interface rules                                                        #
# --------------------------------------------------------------------------- #

DEBUG_RULES: Dict[str, List[ScopeItem]] = {
    "JTAG": [
        _si("dbg-jtag", "Hardware & Debug",
            "JTAG access & lockdown testing",
            "Determine whether JTAG is accessible on production hardware.",
            ["Probe for active/unlocked JTAG (boundary scan, TAP discovery)",
             "Firmware/memory extraction via JTAG",
             "Debug-authentication and lifecycle (lock) state verification"],
            "An unlocked JTAG port typically yields full firmware extraction and "
            "secure-boot bypass, undermining all software controls.",
            ["ISO/SAE 21434"],
            ["JTAGulator", "OpenOCD", "Logic analyzer", "Bus Pirate"],
            Risk.CRITICAL),
    ],
    "SWD": [
        _si("dbg-swd", "Hardware & Debug",
            "SWD access & lockdown testing",
            "Check Serial-Wire-Debug accessibility and read-out protection.",
            ["Probe for active SWD",
             "Read-out protection (RDP) level verification and bypass attempts",
             "Firmware extraction via SWD"],
            "SWD on MCUs without enforced read-out protection allows direct "
            "firmware dumping.",
            ["ISO/SAE 21434"],
            ["OpenOCD", "ST-Link/J-Link", "Logic analyzer"],
            Risk.CRITICAL),
    ],
    "UART / Serial Console": [
        _si("dbg-uart", "Hardware & Debug",
            "UART / serial console testing",
            "Find and assess serial consoles left on the board.",
            ["Locate UART test points and identify baud/pinout",
             "Access to bootloader (U-Boot) or OS shell",
             "Authentication on any exposed console"],
            "An exposed root/boot console on UART is a fast path to full control "
            "and is extremely common on infotainment boards.",
            ["ISO/SAE 21434"],
            ["USB-UART adapter", "Logic analyzer", "PuTTY/minicom"],
            Risk.HIGH),
    ],
    "Trace Port (ETM/ITM)": [
        _si("dbg-trace", "Hardware & Debug",
            "Trace-port exposure testing",
            "Confirm trace interfaces are disabled in production.",
            ["Detect active trace ports",
             "Information leakage via trace"],
            "Active trace interfaces can leak execution and data, aiding other "
            "attacks.",
            ["ISO/SAE 21434"],
            ["Trace probe", "Logic analyzer"],
            Risk.LOW),
    ],
    "Bootloader / Flash Programming": [
        _si("dbg-bootloader", "Hardware & Debug",
            "Bootloader / flash interface testing",
            "Assess bootloader command interfaces and flash protection.",
            ["Vendor/SoC bootloader mode access (e.g., serial download mode)",
             "Read/write protection on external flash",
             "Authentication of bootloader update commands"],
            "Bootloader download modes and unprotected external flash routinely "
            "allow firmware extraction and modification.",
            ["ISO/SAE 21434"],
            ["SoC flashing tools", "SPI/eMMC reader", "flashrom"],
            Risk.HIGH),
    ],
    "Exposed Test Points": [
        _si("dbg-testpoints", "Hardware & Debug",
            "PCB test-point / interface discovery",
            "Identify undocumented debug/interface test points.",
            ["Map and probe unlabeled test points and headers",
             "Identify exposed buses (SPI/I2C/eMMC) for chip-off or in-circuit access"],
            "Undocumented test points often expose the very interfaces declared as "
            "'disabled', so independent discovery is essential.",
            ["ISO/SAE 21434"],
            ["Multimeter", "Logic analyzer", "Microscope", "JTAGulator"],
            Risk.MEDIUM),
    ],
}


# --------------------------------------------------------------------------- #
# Software-platform rules                                                      #
# --------------------------------------------------------------------------- #

PLATFORM_RULES: Dict[str, List[ScopeItem]] = {
    "AUTOSAR Classic": [
        _si("plat-autosar-c", "Firmware & Platform",
            "AUTOSAR Classic configuration review",
            "Review the Classic stack's security configuration.",
            ["SecOC configuration and key management (if used)",
             "Diagnostic (DCM) and communication (Com) stack hardening",
             "Crypto stack (Csm/CryIf) usage review"],
            "Misconfigured AUTOSAR Classic stacks (e.g., SecOC disabled on critical "
            "PDUs) silently remove protections.",
            ["ISO/SAE 21434"],
            ["Config review", "Static analysis"],
            Risk.MEDIUM),
    ],
    "AUTOSAR Adaptive": [
        _si("plat-autosar-a", "Firmware & Platform",
            "AUTOSAR Adaptive platform testing",
            "Assess the POSIX-based Adaptive platform and its services.",
            ["IAM (Identity & Access Management) policy enforcement",
             "ara::com / SOME/IP service authorization",
             "Process isolation and update (UCM) integrity"],
            "Adaptive platform runs richer software with network services; access "
            "control and isolation become first-class concerns.",
            ["ISO/SAE 21434"],
            ["Config review", "Dynamic testing", "Fuzzing"],
            Risk.HIGH),
    ],
    "Android Automotive OS (AAOS)": [
        _si("plat-aaos", "Firmware & Platform",
            "Android Automotive OS testing",
            "Test the AAOS application and platform security boundaries.",
            ["App sandboxing, permissions, and exported components",
             "Vehicle HAL (VHAL) access control from apps",
             "System hardening (SELinux, verified boot, debuggability)",
             "Privilege escalation from app to system/vehicle network"],
            "AAOS exposes a large app surface that must be strictly isolated from "
            "vehicle control via the VHAL.",
            ["ISO/SAE 21434"],
            ["drozer", "Frida", "apktool", "adb", "MobSF"],
            Risk.HIGH),
    ],
    "Embedded Linux": [
        _si("plat-linux", "Firmware & Platform",
            "Embedded Linux hardening review",
            "Assess the Linux userland and kernel hardening.",
            ["Running services, listening ports, and exposed daemons",
             "File permissions, credentials, and secrets on disk",
             "Kernel version / known-CVE exposure and mitigations",
             "Privilege separation and sandboxing"],
            "Embedded Linux head units accumulate services and outdated components; "
            "default credentials and stale CVEs are routine findings.",
            ["ISO/SAE 21434"],
            ["nmap", "LinPEAS", "firmware extraction + analysis", "Lynis"],
            Risk.HIGH),
    ],
    "QNX": [
        _si("plat-qnx", "Firmware & Platform",
            "QNX configuration review",
            "Review QNX service and resource-manager exposure.",
            ["Exposed resource managers / services and their access control",
             "Filesystem permissions and secrets",
             "Known-CVE exposure"],
            "QNX is common in clusters/gateways; its message-passing services need "
            "explicit access control review.",
            ["ISO/SAE 21434"],
            ["Firmware analysis", "Config review"],
            Risk.MEDIUM),
    ],
    "FreeRTOS / other RTOS": [
        _si("plat-rtos", "Firmware & Platform",
            "RTOS firmware analysis",
            "Analyze the RTOS firmware for memory-safety and logic flaws.",
            ["Firmware extraction and reverse engineering",
             "Memory-safety review of input-handling code",
             "Task isolation / privilege boundaries (if MPU used)"],
            "Bare-metal/RTOS firmware often parses untrusted input with little "
            "isolation, making memory-safety review high-value.",
            ["ISO/SAE 21434"],
            ["Ghidra", "binwalk", "AFL (harnessed)"],
            Risk.MEDIUM),
    ],
    "Hypervisor / Virtualization": [
        _si("plat-hypervisor", "Firmware & Platform",
            "Hypervisor isolation testing",
            "Test isolation between virtualized domains.",
            ["Inter-VM isolation (memory, devices, shared channels)",
             "Hypercall interface attack surface",
             "Escape from a low-trust VM to host or high-trust VM"],
            "Mixed-criticality consolidation relies on the hypervisor; an escape "
            "collapses the separation between infotainment and safety domains.",
            ["ISO/SAE 21434"],
            ["Custom test harness", "Fuzzing of hypercall interface"],
            Risk.HIGH),
    ],
}


# --------------------------------------------------------------------------- #
# Backend / cloud rules                                                        #
# --------------------------------------------------------------------------- #

BACKEND_RULES: Dict[str, List[ScopeItem]] = {
    "OTA Update Server": [
        _si("be-ota", "Backend & Cloud",
            "OTA update integrity (server + client)",
            "Test the end-to-end update mechanism for integrity and rollback.",
            ["Signature verification on the device (accept unsigned/modified images?)",
             "Anti-rollback / downgrade protection",
             "MITM of the update channel and forced update content",
             "Authorization on the OTA server (campaign targeting)"],
            "OTA is a fleet-wide remote code path; a signing or downgrade flaw is "
            "among the highest-impact issues possible.",
            ["UNECE R156 (SUMS)", "ISO 24089", "ISO/SAE 21434"],
            ["Burp Suite", "mitmproxy", "Custom update client", "Binary diffing"],
            Risk.CRITICAL),
    ],
    "Telematics / Connected-Car Cloud": [
        _si("be-cloud", "Backend & Cloud",
            "Connected-car cloud testing",
            "Test the cloud APIs and tenant isolation behind connected features.",
            ["Authentication and session management",
             "Authorization / IDOR across vehicles and accounts",
             "Remote command APIs (lock, locate, start) abuse",
             "Account takeover and VIN-based enumeration"],
            "Cloud authorization flaws (IDOR) repeatedly allow remote control of "
            "other people's vehicles at scale.",
            ["ISO/SAE 21434", "UNECE R155 (CSMS)"],
            ["Burp Suite", "OWASP ZAP", "Custom API tooling"],
            Risk.CRITICAL),
    ],
    "Mobile Companion App": [
        _si("be-mobile", "Backend & Cloud",
            "Mobile companion app testing",
            "Test the companion app and its backend interactions.",
            ["Secret/credential storage and certificate pinning",
             "API authorization via the app (IDOR, command abuse)",
             "Local data protection and deep-link/intent handling",
             "Reverse engineering for hardcoded keys/endpoints"],
            "The mobile app is an attacker-controllable client to powerful vehicle "
            "APIs; it both leaks secrets and exposes the backend.",
            ["ISO/SAE 21434"],
            ["MobSF", "Frida", "Burp Suite", "apktool / Hopper"],
            Risk.HIGH),
    ],
    "Web Portal / Dealer Tools": [
        _si("be-web", "Backend & Cloud",
            "Web portal / dealer-tool testing",
            "Test privileged web applications for the usual web flaws + abuse.",
            ["OWASP-style web testing (authz, injection, SSRF, etc.)",
             "Privilege boundaries between dealer/admin/customer roles",
             "Access to vehicle data and remote actions"],
            "Dealer/admin portals carry high-privilege access to fleets and are a "
            "frequent lateral path into the connected-car backend.",
            ["ISO/SAE 21434"],
            ["Burp Suite", "OWASP ZAP", "nuclei"],
            Risk.HIGH),
    ],
    "Digital Key Cloud": [
        _si("be-keycloud", "Backend & Cloud",
            "Digital key cloud testing",
            "Test key provisioning, sharing, and revocation flows.",
            ["Key issuance, sharing, and revocation authorization",
             "Replay/abuse of provisioning tokens",
             "Cross-account key access"],
            "Cloud-side flaws in digital-key lifecycle can grant attackers "
            "persistent, revocation-resistant vehicle access.",
            ["ISO/SAE 21434"],
            ["Burp Suite", "Custom API tooling"],
            Risk.HIGH),
    ],
    "EV Charging Network Backend": [
        _si("be-evnet", "Backend & Cloud",
            "EV charging backend (OCPP/PnC) testing",
            "Test the charging network backend and billing interfaces.",
            ["OCPP authentication and message authorization",
             "Plug & Charge certificate lifecycle on the backend",
             "Billing manipulation and cross-account access"],
            "Charging backends tie identity, authorization, and money together; "
            "flaws enable fraud and service disruption.",
            ["ISO 15118", "ISO/SAE 21434"],
            ["Burp Suite", "OCPP test tooling"],
            Risk.HIGH),
    ],
    "REST/GraphQL APIs": [
        _si("be-api", "Backend & Cloud",
            "API security testing",
            "Test the exposed APIs for authn/authz and input flaws.",
            ["Authentication and token handling",
             "Object/function-level authorization (BOLA/BFLA)",
             "Input validation, injection, and rate limiting",
             "GraphQL introspection / query-depth abuse (if applicable)"],
            "APIs are the backbone of connected services; broken object-level "
            "authorization is the most common high-impact API flaw.",
            ["ISO/SAE 21434"],
            ["Burp Suite", "OWASP ZAP", "Postman", "graphql-cop"],
            Risk.HIGH),
    ],
}


# --------------------------------------------------------------------------- #
# Security-mechanism rules (test the *claimed* defenses)                       #
# --------------------------------------------------------------------------- #

SECURITY_RULES: Dict[str, List[ScopeItem]] = {
    "Secure Boot / Chain of Trust": [
        _si("sec-secureboot", "Cryptography & Boot",
            "Secure boot / chain-of-trust validation",
            "Verify the boot chain actually rejects modified images.",
            ["Attempt to boot modified/unsigned firmware at each stage",
             "Identify gaps in the chain (unverified stages/partitions)",
             "Glitching / fault-injection feasibility against the boot check"],
            "Secure boot is the foundation of every other software control; a gap "
            "or bypass invalidates the rest of the security model.",
            ["ISO/SAE 21434"],
            ["Glitching rigs (ChipWhisperer)", "Firmware modification + flash"],
            Risk.CRITICAL),
    ],
    "HSM / SHE (hardware security module)": [
        _si("sec-hsm", "Cryptography & Boot",
            "HSM/SHE key protection review",
            "Confirm keys are actually protected by the HSM/SHE and not extractable.",
            ["Key storage and non-extractability verification",
             "Use of HSM for boot, SecOC, and crypto operations",
             "Side-channel / fault feasibility against key use"],
            "An HSM only helps if keys never leave it and all sensitive operations "
            "use it; misuse re-exposes the keys.",
            ["ISO/SAE 21434"],
            ["ChipWhisperer (side-channel)", "Firmware analysis"],
            Risk.HIGH),
    ],
    "SecOC (Secure Onboard Communication)": [
        _si("sec-secoc", "Cryptography & Boot",
            "SecOC message authentication testing",
            "Verify SecOC actually protects the messages that matter.",
            ["Coverage: which PDUs are authenticated vs. left unprotected",
             "Freshness/counter handling and replay resistance",
             "MAC verification enforcement (fail-open behavior?)",
             "Key provisioning and management"],
            "SecOC is frequently applied to only some messages or fails open; "
            "verifying real coverage and enforcement is essential.",
            ["ISO/SAE 21434"],
            ["CANoe", "Custom SecOC tooling", "Bus capture analysis"],
            Risk.HIGH),
    ],
    "UDS Security Access (0x27) / Authentication (0x29)": [
        _si("sec-secaccess", "Diagnostics & Access Control",
            "Diagnostic access-control strength testing",
            "Test the strength of diagnostic authentication.",
            ["Seed/key algorithm strength and reuse across ECUs",
             "Brute-force resistance, delays, and lockouts",
             "0x29 certificate-based authentication validation (if used)"],
            "Weak or shared seed/key schemes are a classic way to unlock flashing "
            "and memory access on production ECUs.",
            ["ISO 14229", "ISO/SAE 21434"],
            ["Custom seed/key brute-forcer", "CANoe", "udsoncan"],
            Risk.HIGH),
    ],
    "Immobilizer": [
        _si("sec-immo", "Cryptography & Boot",
            "Immobilizer security testing",
            "Assess the immobilizer's resistance to bypass and cloning.",
            ["Transponder authentication strength",
             "Bypass via diagnostic or component swap",
             "Key-learning procedure abuse"],
            "Immobilizer bypass directly enables theft and is often achievable via "
            "diagnostic key-learning weaknesses.",
            ["ISO/SAE 21434"],
            ["RF/transponder tooling", "Diagnostic tooling"],
            Risk.HIGH),
    ],
    "Gateway Firewall / IDS": [
        _si("sec-gateway", "In-Vehicle Networks",
            "Gateway firewall / IDS effectiveness testing",
            "Verify the central gateway enforces the claimed segmentation.",
            ["Cross-domain message filtering effectiveness",
             "Diagnostic routing restrictions",
             "IDS detection coverage and evasion",
             "Fail-open behavior under load/DoS"],
            "The gateway is the primary internal containment boundary; if filtering "
            "is incomplete, a compromised low-trust ECU reaches critical buses.",
            ["ISO/SAE 21434"],
            ["CANoe", "Custom traffic generators", "SavvyCAN"],
            Risk.HIGH),
    ],
    "Message/Firmware Signing": [
        _si("sec-signing", "Cryptography & Boot",
            "Signature verification testing",
            "Confirm signatures are actually verified before trust is granted.",
            ["Acceptance of unsigned/modified artifacts",
             "Algorithm/key strength and key management",
             "Downgrade and signature-stripping attempts"],
            "Signing only helps if verification is correct and mandatory; "
            "skipped/optional verification is a common implementation flaw.",
            ["ISO/SAE 21434", "UNECE R156 (SUMS)"],
            ["Binary analysis", "Custom artifact crafting"],
            Risk.HIGH),
    ],
    "Disk / Flash Encryption": [
        _si("sec-encryption", "Cryptography & Boot",
            "Storage encryption review",
            "Verify sensitive data at rest is actually protected.",
            ["Coverage of encryption (which partitions/data)",
             "Key derivation and storage (tied to HSM/secure element?)",
             "Offline extraction of plaintext secrets"],
            "Flash often holds keys and credentials; weak or partial encryption "
            "lets chip-off attacks recover secrets.",
            ["ISO/SAE 21434"],
            ["eMMC/SPI reader", "Forensic analysis"],
            Risk.MEDIUM),
    ],
}


# --------------------------------------------------------------------------- #
# Combination rules (depend on more than one input)                           #
# --------------------------------------------------------------------------- #

def combination_items(profile) -> List[ScopeItem]:
    """ScopeItems that only make sense for specific input *combinations*."""
    items: List[ScopeItem] = []

    wireless = {"Cellular (4G/5G)", "Wi-Fi", "Bluetooth / BLE"}
    has_wireless = any(i in wireless for i in profile.external_interfaces)
    has_bus = bool(profile.in_vehicle_networks)

    if has_wireless and has_bus:
        items.append(_si(
            "combo-pivot", "Attack Chains",
            "Remote-to-CAN pivot / lateral movement",
            "Demonstrate (or disprove) an end-to-end path from a wireless entry "
            "point to a safety-relevant in-vehicle network.",
            ["Chain an external entry point to internal bus access",
             "Test segmentation between connectivity and vehicle domains",
             "Assess blast radius once an external interface is compromised"],
            "Real-world impact comes from chaining; a remote entry point that "
            "reaches CAN is the difference between a nuisance and a safety issue.",
            ["ISO/SAE 21434", "UNECE R155 (CSMS)"],
            ["End-to-end test setup", "CANoe", "Custom tooling"],
            Risk.CRITICAL))

    debug_present = bool(profile.debug_interfaces)
    secureboot_claimed = "Secure Boot / Chain of Trust" in profile.security_mechanisms
    if debug_present and secureboot_claimed:
        items.append(_si(
            "combo-debug-secureboot", "Attack Chains",
            "Secure-boot bypass via debug interface",
            "Use available debug access to challenge the secure-boot guarantee.",
            ["Leverage debug access to read/modify boot-relevant code or fuses",
             "Confirm debug lock state is enforced in production lifecycle"],
            "Debug access and secure boot are directly at odds; if debug is live, "
            "the secure-boot claim must be re-validated against it.",
            ["ISO/SAE 21434"],
            ["OpenOCD", "ChipWhisperer", "Firmware tooling"],
            Risk.CRITICAL))

    has_backend = bool(profile.backend_components)
    if has_backend and "Mobile Companion App" in profile.backend_components:
        items.append(_si(
            "combo-app-fleet", "Attack Chains",
            "App-to-fleet authorization abuse",
            "Test whether one app/account can act on other vehicles via the backend.",
            ["Cross-account / cross-vehicle command and data access",
             "VIN/identifier enumeration leading to fleet-wide reach"],
            "The highest-impact connected-car bugs are authorization flaws that "
            "scale from one account to the whole fleet.",
            ["ISO/SAE 21434", "UNECE R155 (CSMS)"],
            ["Burp Suite", "Custom API tooling"],
            Risk.CRITICAL))

    return items


# Registry tying each profile field to its catalog, for the engine to iterate.
CATALOG_BY_FIELD = {
    "external_interfaces": INTERFACE_RULES,
    "in_vehicle_networks": NETWORK_RULES,
    "protocols": PROTOCOL_RULES,
    "debug_interfaces": DEBUG_RULES,
    "software_platforms": PLATFORM_RULES,
    "backend_components": BACKEND_RULES,
    "security_mechanisms": SECURITY_RULES,
}
