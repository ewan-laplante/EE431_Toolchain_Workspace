# Create a new top-level layout
load Sklansky_4bit_Placement_Test

# Place NAND
box values 0um 0um 1um 1um
getcell NAND child ll parent ll

# Place XOR
box values 100um 0um 101um 1um
getcell XOR child ll parent ll

# Place AND
box values 250um 0um 251um 1um
getcell AND child ll parent ll

# Place OR
box values 400um 0um 401um 1um
getcell OR child ll parent ll

# Save the generated layout
save Sklansky_4bit_Placement_Test

# Check DRC
select top cell
expand
drc style drc(full)
drc catchup

puts "PLACEMENT_DRC_ERRORS: [drc list count total]"

quit -noprompt
