#!/bin/bash
# Runs on the UNO Q (started by deploy/laptop/update-board.ps1): installs the files from /tmp/twinproof-update.
set -e
U=/tmp/twinproof-update
A=~/ArduinoApps/twinproof-alert
S=$A/sketch/sketch.ino
sudo cp --backup=numbered $U/*.py /opt/twinproof/backend/twinproof/
sudo cp --backup=numbered $U/profiles.yaml /opt/twinproof/lab/
if [ -f $U/dist/index.html ]; then                # dashboard: keep the previous build as dist.old
  D=/opt/twinproof/frontend
  sudo rm -rf $D/dist.new $D/dist.old
  if [ -d $D/dist ]; then sudo cp -a $D/dist $D/dist.new; fi   # start from the current build: fonts and pictures
  sudo mkdir -p $D/dist.new                                     # are not in the package, the board keeps its copies
  sudo cp -r $U/dist/. $D/dist.new/
  if [ -d $D/dist ]; then sudo mv $D/dist $D/dist.old; fi
  sudo mv $D/dist.new $D/dist
  echo "Dashboard: updated (previous build kept in $D/dist.old)"
fi
sudo systemctl restart twinproof
echo "TwinProof: $(systemctl is-active twinproof)"
if ! cmp -s $U/sketch.ino $S; then
  cp $S ~/sketch.ino.old
  cp $U/sketch.ino $S
  arduino-app-cli app stop $A || true
  if ! arduino-app-cli app start $A; then
    echo "The new LED program did not start. Putting the old one back."
    cp ~/sketch.ino.old $S
    arduino-app-cli app start $A
    exit 1
  fi
fi
echo BOARD UPDATED
