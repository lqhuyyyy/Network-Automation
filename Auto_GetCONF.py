import time
from datetime import datetime
from netmiko import ConnectHandler

# ==========================================
# 1. DEVICE CONSOLE CONNECTIONS
# ==========================================
console_devices = {
    "IOU2": {"device_type": "cisco_ios_telnet", "host": "127.0.0.1", "port": 5000},
    "IOU4": {"device_type": "cisco_ios_telnet", "host": "127.0.0.1", "port": 5001},
    "IOU1": {"device_type": "cisco_ios_telnet", "host": "127.0.0.1", "port": 5002},
    "IOU3": {"device_type": "cisco_ios_telnet", "host": "127.0.0.1", "port": 5003},
}

# ==========================================
# 2. LIST OF VERIFICATION COMMANDS
# ==========================================
verification_commands = {
    "1. INTERFACE STATUS": "show ip interface brief",
    "2. OSPF NEIGHBORS": "show ip ospf neighbor",
    "3. OSPF ROUTING TABLE": "show ip route ospf",
    "4. CONFIGURED USERS": "show running-config | include username",
    "5. SSH SERVICE STATUS": "show ip ssh",
    "6. VTY (REMOTE ACCESS) CONFIG": "show running-config | section line vty",
    "7. MOTD BANNER": "show running-config | include banner",
}


# ==========================================
# 3. AUTOMATION EXECUTION
# ==========================================
def main():
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_filename = f"Verification_Report_{timestamp}.txt"

    print(f"=== STARTING AUTOMATED NETWORK VERIFICATION ===")
    print(f"[*] Report will be saved to: {report_filename}\n")

    with open(report_filename, "w", encoding="utf-8") as report_file:
        report_file.write(f"NETWORK VERIFICATION REPORT\n")
        report_file.write(
            f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        )
        report_file.write("=" * 50 + "\n\n")

        for hostname, device_info in console_devices.items():
            print(f"[+] Connecting to {hostname} (Port {device_info['port']})...")

            try:
                # Establish connection
                connection = ConnectHandler(**device_info)
                connection.write_channel("\r\n\r\n")
                time.sleep(1)

                if ">" in connection.find_prompt():
                    connection.enable()

                # Disable pagination (stops the --More-- prompt)
                connection.send_command_timing("terminal length 0")

                # Write header for the router in the report
                report_file.write(
                    f"\\/\\/\\/\\/\\/\\/ DEVICE: {hostname} \\/\\/\\/\\/\\/\\/\n\n"
                )

                # Execute each command and save output
                for section_name, cmd in verification_commands.items():
                    print(f"    -> Running: {cmd}")
                    output = connection.send_command(cmd)

                    # Formatting the output in the text file
                    report_file.write(f"--- {section_name} ---\n")
                    report_file.write(f"Command: {cmd}\n")
                    report_file.write(f"{output}\n")
                    report_file.write("-" * 40 + "\n\n")

                report_file.write(
                    "/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\\/\n\n\n"
                )

                connection.disconnect()
                print(f"[v] Finished collecting data from {hostname}.\n")

            except Exception as e:
                error_msg = f"[X] ERROR connecting to {hostname}: {str(e)}"
                print(error_msg)
                report_file.write(f"{error_msg}\n\n")

    print(f"=== VERIFICATION COMPLETE ===")
    print(f"[*] Please open '{report_filename}' to review the results.")


if __name__ == "__main__":
    main()
