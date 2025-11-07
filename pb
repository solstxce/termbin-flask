#!/bin/bash
# Pastebin wrapper - works like netcat but uses HTTP
# Usage: cat file.txt | pb
#        echo "text" | pb

curl -X POST --data-binary @- https://fc.thekvhkc.xyz/upload 2>/dev/null
