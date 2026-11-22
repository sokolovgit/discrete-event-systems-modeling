#!/bin/zsh
# Підтвердити в AnyLogic перезавантаження змінених на диску моделей (і відкинути автозбереження)
osascript -e 'tell application "System Events" to tell process "AnyLogic" to set frontmost to true' -e 'delay 2'
for i in 1 2 3; do
  W=$(osascript -e 'tell application "System Events" to tell process "AnyLogic" to get name of every window')
  if [[ $W == *"Model was changed"* ]]; then
    osascript -e 'tell application "System Events" to tell process "AnyLogic" to click button "Yes" of window "Model was changed"' -e 'delay 3' >/dev/null 2>&1 || osascript -e 'tell application "System Events" to key code 36' -e 'delay 3'
  elif osascript -e 'tell application "System Events" to tell process "AnyLogic" to exists radio button "Discard autosave and open original model." of window "AnyLogic"' 2>/dev/null | grep -q true; then
    osascript -e 'tell application "System Events" to tell process "AnyLogic"' -e 'click radio button "Discard autosave and open original model." of window "AnyLogic"' -e 'click button "OK" of window "AnyLogic"' -e 'delay 3' -e 'end tell'
  fi
done
