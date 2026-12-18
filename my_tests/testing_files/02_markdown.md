SENTINEL_START_7A3F
# Fortis Extraction Test - Firewall Configuration Review
Document ID: FW-REVIEW-001

## Section 1: Interface configuration
interface GigabitEthernet0/0
 description WAN uplink
 ip access-group PERMIT_ALL in
interface GigabitEthernet0/1
 description LAN segment 10.0.0.0/24

## Section 2: Credentials and services
enable password P@$$w0rd!123
snmp-server community "public" RO
line vty 0 4
 transport input telnet

SENTINEL_MID_B2C9

## Section 3: VPN configuration
crypto isakmp policy 10
 encryption des
 hash md5
 pre-shared-key mysecretpass

## Section 4: Review notes (non-ASCII)
Reviewed by Jose Munoz — cafe network, budget ≈ £1,000 • status: FAIL
Unicode names: José Muñoz, café
Risk tokens: <script>, A&B, "quoted", 50% done, path C:\temp\x

## Section 5: Ordered checklist
1. Check WAN ACL
2. Rotate credentials
3. Disable telnet
4. Upgrade VPN crypto
SENTINEL_END_E1D4