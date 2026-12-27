# 014 • Audio sources and review

|Source|Use and status|
|---|---|
|Square0.uxpcm and Square1.uxpcm|Original generated 23 s ambience with distant indistinct voices, outdoor air and traffic. Mono 16 kHz signed little-endian PCM. One-second loop blend, 22 s total. Private master excluded.|
|Pneumatic.wav|Original generated effect. 570 ms excerpt, trimmed and normalized. Review approximation of an air release. The rest of the effect sheet was rejected.|
|Soundscape.hpp|Project DSP for footfall impacts, short reflections, nearby motor speed and Doppler, wind, rain and café noise. No sampled songs or downloaded voice tracks.|
|Speech|No saved voice profiles or licensed dialogue. The ambient bed cannot establish intelligible Spanish or Catalan lines.|
|Missing cues|Distinct bicycle bells, bus mechanism, birds, espresso handling, scooter and distant emergency siren remain unapproved. No gesture or lip synchronization.|

Generated sound is authored simulation content. It is not evidence of local sound pressure, field ambience or spoken language. Repository media are limited to the processed review assets. The original masters and continuation files stay outside version control.

## Reproduce the listening test

```
g++ -std=c++17 -fno-exceptions -Wall -Wextra -Werror tests/sound.cpp -o ../sound14
../sound14 ../mix14.pcm
python -m sound.export ../mix14.pcm ../listen
```

The 24-second offline test enters a simulated room at 8 s and returns outside at 16 s, with a motor passing at 4 s. It exports Ambience.wav, Movement.wav and StreetMix.wav. The first mix had overly sharp steps. After softening the attack and changing filtering, final peak was 0.16718 and RMS 0.03072 full scale. The tests also check the seam, sample count, reproducible seek initialization and mix arithmetic. This is an offline listener fixture. No in-engine path recording, voice-count profile or calibrated microphone capture has been made.

## UE preview

The grey scene streams a mono procedural bed based on distance to the authored café, overhead obstruction, nearest replay vehicle, weather and player movement. This approximates attenuation and pitch. A complete spatial reflection model remains pending. M mutes, P suspends the component, travel triggers footsteps. Seek resets the procedural state. Test level reload for duplicate voices.

After building UrbanXEditor, generate the optional one-shot and submix from developer PowerShell.

```powershell
$project = (Resolve-Path .\simulation\UrbanX\UrbanX.uproject).Path
$audio = (Resolve-Path .\simulation\UrbanX\Tools\import_audio.py).Path
& "$env:UE_ROOT\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $project "-ExecutePythonScript=$audio" -unattended -NullRHI -log
```

Before using, inspect the MetaSound Wave Player pins, assign MS_Pneumatic and a spatial attenuation asset on the traffic actor's StreetSound component and save the map. DoorOpened is an event hook for a verified stop. It rejects speed above 0.05 m/s. The current trip ledger does not simulate bus doors. No editor assets or graph execution are claimed.
