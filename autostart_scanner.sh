#!/bin/bash

# Auto-Start Mechanisms Scanner
# Identifies all configured auto-start mechanisms on Linux systems

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Function to print section headers
print_section() {
    echo -e "\n${CYAN}===============================================${NC}"
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}===============================================${NC}"
}

# Function to print subsection headers
print_subsection() {
    echo -e "\n${BLUE}--- $1 ---${NC}"
}

# Function to check if file exists and is readable
check_file() {
    if [ -f "$1" ] && [ -r "$1" ]; then
        return 0
    else
        return 1
    fi
}

# Function to check if directory exists and is readable
check_dir() {
    if [ -d "$1" ] && [ -r "$1" ]; then
        return 0
    else
        return 1
    fi
}

echo -e "${GREEN}Auto-Start Mechanisms Scanner${NC}"
echo -e "${GREEN}Generated on: $(date)${NC}"
echo -e "${GREEN}Hostname: $(hostname)${NC}"
echo -e "${GREEN}User: $(whoami)${NC}"

# 1. SYSTEMD SERVICES
print_section "SYSTEMD SERVICES"

print_subsection "System Services (Enabled)"
if command -v systemctl >/dev/null 2>&1; then
    echo -e "${YELLOW}System-wide enabled services:${NC}"
    systemctl list-unit-files --type=service --state=enabled --no-pager | grep -v "^UNIT FILE" | head -n -2
    
    print_subsection "User Services (Enabled)"
    echo -e "${YELLOW}User-level enabled services:${NC}"
    systemctl --user list-unit-files --type=service --state=enabled --no-pager 2>/dev/null | grep -v "^UNIT FILE" | head -n -2 || echo "No user services or systemctl --user not available"
    
    print_subsection "Currently Running Services"
    echo -e "${YELLOW}Currently active services:${NC}"
    systemctl list-units --type=service --state=active --no-pager | grep -v "^UNIT" | head -n -7
else
    echo -e "${RED}systemctl not found${NC}"
fi

# 2. SYSTEMD TIMERS
print_section "SYSTEMD TIMERS"
if command -v systemctl >/dev/null 2>&1; then
    echo -e "${YELLOW}Enabled timers:${NC}"
    systemctl list-unit-files --type=timer --state=enabled --no-pager | grep -v "^UNIT FILE" | head -n -2
    
    echo -e "\n${YELLOW}Active timers:${NC}"
    systemctl list-timers --no-pager | head -n -2
else
    echo -e "${RED}systemctl not found${NC}"
fi

# 3. LEGACY INIT.D SCRIPTS
print_section "LEGACY INIT.D SCRIPTS"
if check_dir "/etc/init.d"; then
    echo -e "${YELLOW}Scripts in /etc/init.d:${NC}"
    ls -la /etc/init.d/ | grep -v "^total" | grep -v "^d"
    
    # Check runlevel links
    for runlevel in 0 1 2 3 4 5 6; do
        if check_dir "/etc/rc${runlevel}.d"; then
            startup_scripts=$(ls /etc/rc${runlevel}.d/S* 2>/dev/null | wc -l)
            if [ $startup_scripts -gt 0 ]; then
                echo -e "\n${YELLOW}Runlevel ${runlevel} startup scripts:${NC}"
                ls -la /etc/rc${runlevel}.d/S* | awk '{print $9, $11}'
            fi
        fi
    done
else
    echo -e "${RED}/etc/init.d not found${NC}"
fi

# 4. RC.LOCAL
print_section "RC.LOCAL"
if check_file "/etc/rc.local"; then
    echo -e "${YELLOW}/etc/rc.local exists and contains:${NC}"
    cat /etc/rc.local
else
    echo -e "${RED}/etc/rc.local not found${NC}"
fi

# 5. CRON JOBS
print_section "CRON JOBS"

print_subsection "System Crontab"
if check_file "/etc/crontab"; then
    echo -e "${YELLOW}/etc/crontab:${NC}"
    cat /etc/crontab
else
    echo -e "${RED}/etc/crontab not found${NC}"
fi

print_subsection "System Cron Directories"
for dir in /etc/cron.d /etc/cron.daily /etc/cron.hourly /etc/cron.monthly /etc/cron.weekly; do
    if check_dir "$dir"; then
        files=$(ls -1 "$dir" 2>/dev/null | wc -l)
        if [ $files -gt 0 ]; then
            echo -e "\n${YELLOW}$dir:${NC}"
            ls -la "$dir"
        fi
    fi
done

print_subsection "User Cron Jobs"
echo -e "${YELLOW}Current user's crontab:${NC}"
crontab -l 2>/dev/null || echo "No crontab for current user"

echo -e "\n${YELLOW}All user crontabs:${NC}"
for user in $(cut -f1 -d: /etc/passwd); do
    if sudo crontab -u "$user" -l 2>/dev/null | grep -q "@reboot\|^[^#]"; then
        echo -e "${GREEN}User: $user${NC}"
        sudo crontab -u "$user" -l 2>/dev/null | grep -E "@reboot|^[^#]"
    fi
done 2>/dev/null

# 6. DESKTOP AUTOSTART
print_section "DESKTOP AUTOSTART"

print_subsection "System-wide Desktop Autostart"
if check_dir "/etc/xdg/autostart"; then
    echo -e "${YELLOW}/etc/xdg/autostart:${NC}"
    ls -la /etc/xdg/autostart/*.desktop 2>/dev/null || echo "No .desktop files found"
fi

print_subsection "User Desktop Autostart"
autostart_dir="$HOME/.config/autostart"
if check_dir "$autostart_dir"; then
    echo -e "${YELLOW}$autostart_dir:${NC}"
    ls -la "$autostart_dir"/*.desktop 2>/dev/null || echo "No .desktop files found"
    
    echo -e "\n${YELLOW}Autostart application details:${NC}"
    for desktop_file in "$autostart_dir"/*.desktop; do
        if [ -f "$desktop_file" ]; then
            echo -e "\n${GREEN}$(basename "$desktop_file"):${NC}"
            grep -E "^(Name|Exec|Comment)=" "$desktop_file" 2>/dev/null
        fi
    done
else
    echo -e "${RED}$autostart_dir not found${NC}"
fi

# 7. SHELL PROFILE SCRIPTS
print_section "SHELL PROFILE SCRIPTS"

print_subsection "System-wide Profile Scripts"
for file in /etc/profile /etc/bash.bashrc /etc/bashrc; do
    if check_file "$file"; then
        echo -e "\n${YELLOW}$file exists ($(wc -l < "$file") lines)${NC}"
        # Show any lines that might start programs
        grep -n -E "(^[^#]*&|nohup|daemon|service|systemctl)" "$file" 2>/dev/null || echo "No obvious startup commands found"
    fi
done

if check_dir "/etc/profile.d"; then
    echo -e "\n${YELLOW}/etc/profile.d scripts:${NC}"
    ls -la /etc/profile.d/
fi

print_subsection "User Profile Scripts"
for file in ~/.profile ~/.bashrc ~/.bash_profile ~/.bash_login ~/.zshrc; do
    if check_file "$file"; then
        echo -e "\n${YELLOW}$file exists ($(wc -l < "$file") lines)${NC}"
        # Show any lines that might start programs
        grep -n -E "(^[^#]*&|nohup|daemon|service|systemctl)" "$file" 2>/dev/null || echo "No obvious startup commands found"
    fi
done

# 8. X11 AUTOSTART
print_section "X11 AUTOSTART"

print_subsection "X11 Session Scripts"
for file in ~/.xsessionrc ~/.xsession ~/.xinitrc ~/.xprofile; do
    if check_file "$file"; then
        echo -e "\n${YELLOW}$file:${NC}"
        cat "$file"
    fi
done

# 9. WINDOW MANAGER AUTOSTART
print_section "WINDOW MANAGER AUTOSTART"

print_subsection "Openbox Autostart"
if check_file "$HOME/.config/openbox/autostart"; then
    echo -e "${YELLOW}Openbox autostart:${NC}"
    cat "$HOME/.config/openbox/autostart"
elif check_file "/etc/xdg/openbox/autostart"; then
    echo -e "${YELLOW}System Openbox autostart:${NC}"
    cat "/etc/xdg/openbox/autostart"
else
    echo -e "${RED}No Openbox autostart found${NC}"
fi

print_subsection "LXDE Autostart"
if check_file "$HOME/.config/lxsession/LXDE/autostart"; then
    echo -e "${YELLOW}LXDE autostart:${NC}"
    cat "$HOME/.config/lxsession/LXDE/autostart"
elif check_file "/etc/xdg/lxsession/LXDE/autostart"; then
    echo -e "${YELLOW}System LXDE autostart:${NC}"
    cat "/etc/xdg/lxsession/LXDE/autostart"
else
    echo -e "${RED}No LXDE autostart found${NC}"
fi

# 10. UDEV RULES
print_section "UDEV RULES"
if check_dir "/etc/udev/rules.d"; then
    echo -e "${YELLOW}Custom udev rules that might trigger scripts:${NC}"
    for rule_file in /etc/udev/rules.d/*.rules; do
        if [ -f "$rule_file" ]; then
            if grep -q "RUN\|PROGRAM" "$rule_file" 2>/dev/null; then
                echo -e "\n${GREEN}$(basename "$rule_file"):${NC}"
                grep -n "RUN\|PROGRAM" "$rule_file"
            fi
        fi
    done
fi

# 11. PLYMOUTH BOOT SPLASH
print_section "PLYMOUTH/BOOT CONFIGURATION"
if check_file "/etc/default/grub"; then
    echo -e "${YELLOW}GRUB configuration:${NC}"
    grep -E "GRUB_CMDLINE_LINUX|GRUB_TIMEOUT" /etc/default/grub
fi

if check_file "/boot/firmware/cmdline.txt"; then
    echo -e "\n${YELLOW}Raspberry Pi boot parameters:${NC}"
    cat /boot/firmware/cmdline.txt
fi

if command -v plymouth-set-default-theme >/dev/null 2>&1; then
    echo -e "\n${YELLOW}Plymouth theme:${NC}"
    plymouth-set-default-theme 2>/dev/null || echo "Could not determine Plymouth theme"
fi

# 12. ENVIRONMENT FILES
print_section "ENVIRONMENT FILES"
for file in /etc/environment ~/.pam_environment; do
    if check_file "$file"; then
        echo -e "\n${YELLOW}$file:${NC}"
        cat "$file"
    fi
done

# 13. CUSTOM AUTOSTART SCRIPTS (from the provided files)
print_section "CUSTOM APPLICATION SCRIPTS"
for script in /home/Bot/multi_chamber_control.sh /home/Bot/start_multi_chamber.sh /home/Bot/stop_multi_chamber.sh; do
    if check_file "$script"; then
        echo -e "\n${YELLOW}$script exists and is executable: $([ -x "$script" ] && echo "YES" || echo "NO")${NC}"
    fi
done

# Check if the multi-chamber app is set to autostart
if systemctl list-unit-files | grep -q multi-chamber 2>/dev/null; then
    echo -e "\n${GREEN}Multi-chamber service found in systemd${NC}"
    systemctl status multi-chamber* --no-pager 2>/dev/null
fi

# 14. RUNNING PROCESSES
print_section "CURRENTLY RUNNING PROCESSES"
echo -e "${YELLOW}Processes that might be auto-started:${NC}"
ps aux | grep -E "(python|multi_chamber|fbi|plymouth|unclutter)" | grep -v grep

# 15. SUMMARY
print_section "SUMMARY"
echo -e "${GREEN}Scan completed!${NC}"
echo -e "${YELLOW}Key findings:${NC}"
echo "- Check systemd services for the most common auto-start mechanism"
echo "- Look for .desktop files in autostart directories for GUI applications"
echo "- Review cron jobs for scheduled tasks"
echo "- Check profile scripts for commands that start background processes"
echo "- Examine window manager specific autostart files"
echo ""
echo -e "${CYAN}To disable auto-start items:${NC}"
echo "- systemd: sudo systemctl disable <service-name>"
echo "- Desktop: remove or disable .desktop files in autostart directories"
echo "- Cron: edit with 'crontab -e' or remove files from cron directories"
echo "- Profile scripts: comment out or remove auto-start commands"
