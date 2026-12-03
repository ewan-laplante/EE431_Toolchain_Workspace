load Sklansky_4bit_Power_Routed
select top cell
expand
drc style drc(full)
box values -10000um -10000um 10000um 10000um
drc check
drc catchup
puts "QA_FULL_DRC_COUNT: [drc list count total]"
extract all
ext2spice lvs
ext2spice -o layout.spice
puts "QA_EXTRACTION_COMPLETE"
quit -noprompt
