import time
import re
from netmiko import ConnectHandler

# ==========================================
# 1. INITIAL CONSOLE CONNECTIONS (GNS3 TELNET)
# ==========================================
# Ensure the ports match the console ports in your GNS3 topology

console_devices = {
    "IOU2": {"device_type": "cisco_ios_telnet", "host": "127.0.0.1", "port": 5000},
    "IOU4": {"device_type": "cisco_ios_telnet", "host": "127.0.0.1", "port": 5001},
    "IOU1": {"device_type": "cisco_ios_telnet", "host": "127.0.0.1", "port": 5002},
    "IOU3": {"device_type": "cisco_ios_telnet", "host": "127.0.0.1", "port": 5003},
}

# ==========================================
# 2. CONFIGURATIONS (UNIQUE CREDENTIALS & OSPF)
# ==========================================

device_configs = {
    "IOU2": [
        "hostname IOU2",
        "username minh_iou2 privilege 15 secret Cisco@222",
        "ip domain-name local.lab",
        "crypto key generate rsa modulus 1024",
        "line vty 0 4",
        "login local",
        "transport input ssh",
        "exit",
        "banner motd # Authorized Access Only - Nhom 1 #",
        "interface Ethernet0/0",
        "ip address 192.168.254.1 255.255.255.0",
        "no shutdown",
        "interface Ethernet0/1",
        "ip address 192.168.252.1 255.255.255.0",
        "no shutdown",
        "interface Ethernet1/0",
        "ip address 192.168.1.1 255.255.255.0",
        "no shutdown",
        "router ospf 1",
        "network 192.168.254.0 0.0.0.255 area 0",
        "network 192.168.252.0 0.0.0.255 area 0",
        "network 192.168.1.0 0.0.0.255 area 0",
    ],
    "IOU4": [
        "hostname IOU4",
        "username minh_iou4 privilege 15 secret Cisco@444",
        "ip domain-name local.lab",
        "crypto key generate rsa modulus 1024",
        "line vty 0 4",
        "login local",
        "transport input ssh",
        "exit",
        "banner motd # Authorized Access Only - Nhom 1 #",
        "interface Ethernet0/0",
        "ip address 192.168.252.2 255.255.255.0",
        "no shutdown",
        "interface Ethernet0/1",
        "ip address 192.168.253.1 255.255.255.0",
        "no shutdown",
        "interface Ethernet1/0",
        "ip address 192.168.3.1 255.255.255.0",
        "no shutdown",
        "router ospf 1",
        "network 192.168.252.0 0.0.0.255 area 0",
        "network 192.168.253.0 0.0.0.255 area 0",
        "network 192.168.3.0 0.0.0.255 area 0",
    ],
    "IOU1": [
        "hostname IOU1",
        "username minh_iou1 privilege 15 secret Cisco@111",
        "ip domain-name local.lab",
        "crypto key generate rsa modulus 1024",
        "line vty 0 4",
        "login local",
        "transport input ssh",
        "exit",
        "banner motd # Authorized Access Only - Nhom 1 #",
        "interface Ethernet0/0",
        "ip address 192.168.254.2 255.255.255.0",
        "no shutdown",
        "interface Ethernet0/1",
        "ip address 192.168.253.2 255.255.255.0",
        "no shutdown",
        "interface Ethernet1/0",
        "ip address 192.168.2.1 255.255.255.0",
        "no shutdown",
        "interface Ethernet1/1",
        "ip address 192.168.10.1 255.255.255.0",
        "no shutdown",
        "interface Ethernet0/2",
        "ip address dhcp",
        "no shutdown",
        "router ospf 1",
        "network 192.168.254.0 0.0.0.255 area 0",
        "network 192.168.253.0 0.0.0.255 area 0",
        "network 192.168.2.0 0.0.0.255 area 0",
        "network 192.168.10.0 0.0.0.255 area 0",
        "default-information originate",
    ],
    "IOU3": [
        "hostname IOU3",
        "username minh_iou3 privilege 15 secret Cisco@333",
        "ip domain-name local.lab",
        "crypto key generate rsa modulus 1024",
        "line vty 0 4",
        "login local",
        "transport input ssh",
        "exit",
        "banner motd # Authorized Access Only - Nhom 1 #",
        "interface Ethernet0/0",
        "ip address dhcp",
        "no shutdown",
        "interface Ethernet0/1",
        "ip address 8.8.8.1 255.255.255.0",
        "no shutdown",
    ],
}


# ==========================================
# 3. SYSTEM HEALTH CHECK MODULE
# ==========================================
def run_health_check(connection, hostname):
    """
    Retrieves system status, parses the output using Regex,
    and generates a health report.
    """
    print(f"\n[+] --- Running Health Check for {hostname} ---")

    # Check 1: Interface Status
    print(f"    [*] Fetching Interface Status...")
    int_output = connection.send_command("show ip interface brief")

    # Regex to find interfaces that are 'up' and 'up'
    up_interfaces = re.findall(
        r"(\S+)\s+(\d+\.\d+\.\d+\.\d+)\s+\w+\s+\w+\s+up\s+up", int_output
    )

    if up_interfaces:
        for intf, ip in up_interfaces:
            print(f"        -> Interface {intf} is UP with IP {ip}")
    else:
        print("        -> WARNING: No active interfaces found.")

    # Check 2: Routing/OSPF Neighbors (Skip for IOU3 as it acts as ISP)
    if hostname != "IOU3":
        print(f"    [*] Fetching OSPF Neighbors...")
        ospf_output = connection.send_command("show ip ospf neighbor")

        if "FULL" in ospf_output:
            # Extract IPs of fully adjacent neighbors
            neighbors = re.findall(r"(\d+\.\d+\.\d+\.\d+)\s+\d+\s+FULL", ospf_output)
            print(
                f"        -> OSPF is healthy. Active neighbors: {', '.join(neighbors)}"
            )
        else:
            print(
                "        -> WARNING: No active OSPF neighbors found. Waiting for convergence?"
            )


# ==========================================
# 4. MAIN EXECUTION CONTROLLER
# ==========================================
def main():
    print("=== STARTING NETWORK PROVISIONING AND AUDIT ===")

    for hostname, device_info in console_devices.items():
        print(f"\n=======================================")
        print(f"[*] Connecting to {hostname} via Console port {device_info['port']}...")

        try:
            # Establish Telnet session to GNS3 virtual console
            connection = ConnectHandler(**device_info)

            # Send newlines to bypass initial Cisco boot dialog
            connection.write_channel("\r\n\r\n")
            time.sleep(1)

            # Enter privileged EXEC mode if required
            if ">" in connection.find_prompt():
                connection.enable()

            print(f"[*] Pushing configurations and unique credentials to {hostname}...")
            connection.send_config_set(device_configs[hostname])
            connection.send_command_timing("write memory")

            # Trigger the health scanner module
            run_health_check(connection, hostname)

            connection.disconnect()
            print(f"[*] Successfully disconnected from {hostname}.")

        except Exception as e:
            print(f"[!] CRITICAL ERROR: Failed to connect or configure {hostname}: {e}")

    print("\n=== NETWORK AUTOMATION TASK COMPLETED ===")


if __name__ == "__main__":
    main()
