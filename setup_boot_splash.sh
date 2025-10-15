#!/bin/bash

# Check if logo exists
if [ ! -f "/home/Bot/logo.png" ]; then
    echo "ERROR: logo.png not found in /home/Bot/"
    exit 1
fi

echo "Setting up boot splash with logo from /home/Bot/logo.png"

# Install required packages
sudo apt-get update
sudo apt-get install -y plymouth plymouth-themes fbi

# Create theme directory
sudo mkdir -p /usr/share/plymouth/themes/multi-chamber

# Copy logo
sudo cp /home/Bot/logo.png /usr/share/plymouth/themes/multi-chamber/logo.png
sudo chown root:root /usr/share/plymouth/themes/multi-chamber/logo.png
sudo chmod 644 /usr/share/plymouth/themes/multi-chamber/logo.png

# Create theme script
sudo tee /usr/share/plymouth/themes/multi-chamber/multi-chamber.script > /dev/null << 'EOF'
# Plymouth boot splash script
Window.SetBackgroundTopColor(0.0, 0.0, 0.0);
Window.SetBackgroundBottomColor(0.0, 0.0, 0.0);

logo.image = Image("logo.png");
logo.sprite = Sprite(logo.image);

# Center the logo
logo.x = Window.GetX() + Window.GetWidth()  / 2 - logo.image.GetWidth()  / 2;
logo.y = Window.GetY() + Window.GetHeight() / 2 - logo.image.GetHeight() / 2;
logo.sprite.SetPosition(logo.x, logo.y, 0);
EOF

# Create theme config
sudo tee /usr/share/plymouth/themes/multi-chamber/multi-chamber.plymouth > /dev/null << 'EOF'
[Plymouth Theme]
Name=Multi Chamber
Description=Multi Chamber Test Boot Theme
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/multi-chamber
ScriptFile=/usr/share/plymouth/themes/multi-chamber/multi-chamber.script
EOF

# Install the theme
sudo update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth \
    /usr/share/plymouth/themes/multi-chamber/multi-chamber.plymouth 100

# Set as default theme
sudo update-alternatives --set default.plymouth /usr/share/plymouth/themes/multi-chamber/multi-chamber.plymouth

# Update boot parameters
if ! grep -q "quiet splash" /boot/firmware/cmdline.txt; then
    echo "Adding boot parameters..."
    sudo cp /boot/firmware/cmdline.txt /boot/firmware/cmdline.txt.backup
    sudo sed -i '$ s/$/ quiet splash plymouth.ignore-serial-consoles logo.nologo vt.global_cursor_default=0/' /boot/firmware/cmdline.txt
fi

# Create boot splash service
sudo tee /etc/systemd/system/boot-splash.service > /dev/null << EOF
[Unit]
Description=Boot Splash Screen
Before=lightdm.service
After=plymouth-quit.service

[Service]
Type=oneshot
ExecStart=/usr/bin/fbi -T 1 -noverbose -a /home/Bot/logo.png
ExecStop=/usr/bin/killall fbi
StandardOutput=null
StandardError=null

[Install]
WantedBy=multi-user.target
EOF

# Enable boot splash service
sudo systemctl enable boot-splash.service

# Disable boot messages
sudo tee /etc/sysctl.d/20-quiet-boot.conf > /dev/null << 'EOF'
kernel.printk = 3 3 3 3
EOF

# Update initramfs
echo "Updating initramfs..."
sudo update-initramfs -u

echo "Boot splash setup complete!"
echo "The system will now show your logo during boot."
echo "Please reboot to see the changes."
