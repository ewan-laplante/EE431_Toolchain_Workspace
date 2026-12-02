# Create a new top-level layout
load Sklansky_4bit_Named_Test

# NAND instance
box values 0um 0um 1um 1um
set inst [getcell NAND child ll parent ll]
select cell $inst
identify CV_NAND_01

# XOR instance
box values 100um 0um 101um 1um
set inst [getcell XOR child ll parent ll]
select cell $inst
identify CV_XOR_01

# AND instance
box values 250um 0um 251um 1um
set inst [getcell AND child ll parent ll]
select cell $inst
identify CV_AND_01

# OR instance
box values 400um 0um 401um 1um
set inst [getcell OR child ll parent ll]
select cell $inst
identify CV_OR_01

# Save the named layout
save Sklansky_4bit_Named_Test

puts "PASS: Named placement generated."

quit -noprompt
