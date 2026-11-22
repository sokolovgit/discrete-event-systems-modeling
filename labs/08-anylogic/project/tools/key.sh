#!/bin/zsh
# Натиснути клавіші (коди macOS) лише якщо на передньому плані AnyLogic: key.sh 126 36
app=$(osascript -e 'tell application "System Events" to get name of first process whose frontmost is true')
case $app in
  AnyLogic|Chromium|"AnyLogic Model") ;;
  *) echo "скасовано: на передньому плані '$app', а не AnyLogic" >&2; exit 1 ;;
esac
for code in "$@"; do
  osascript -e "tell application \"System Events\" to key code $code" -e 'delay 0.4'
done
