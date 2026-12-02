16-BIT SKLANSKY P&R INSTALL (existing nested workspace)

Extract this ZIP into:
/home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_16bit_Adder_Workspace/Sklansky_16bit_Adder/workspace

This ZIP contains ONLY magic/pnr16/ and setup_16bit_pnr.sh. It intentionally DOES NOT overwrite existing schematic, gate-master, or project files.
It does not embed an 8-bit .mag because the verified final 8-bit layout must be copied from your actual Docker 8-bit project (the setup script does this).

COMMANDS (from your 16-bit workspace):
  unzip -o Sklansky16_Direct_Workspace_PnR.zip
  sh setup_16bit_pnr.sh
  python3 magic/pnr16/place_16bit.py --output magic/verification/runs/sixteen_placement_trial
  python3 magic/pnr16/pipeline_16bit.py 2>&1 | tee sklansky16_first_attempt.log

Place-only and full pipeline are separate. They create distinct output runs. Magic + SKY130 PDK and Xschem + Netgen are needed for full verification.
This is an experimental 16-bit extension; only its static checks have been run here. Final PASS requires zero independent Magic DRC and unique Netgen LVS match.
