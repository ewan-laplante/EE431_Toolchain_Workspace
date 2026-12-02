# Experimental power tap: G0/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G0/GND"
box values 16.220um 601.720um 16.780um 602.280um
paint metal1
box values 16.320um 601.820um 16.680um 602.180um
paint via1
box values 16.200um 601.700um 16.800um 602.300um
paint metal2
box values 16.300um 601.800um 16.700um 602.200um
paint via2
box values 16.160um 601.660um 16.840um 602.340um
paint metal3
box values 16.260um 601.760um 16.740um 602.240um
paint via3
box values 16.060um 601.560um 16.940um 602.440um
paint metal4
box values -250.380um 601.620um 16.880um 602.380um
paint metal4
box values -250.400um 601.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
box values -250.100um 934.900um -249.900um 935.100um
label GND center metal4
port GND make 15 w
port GND class ground
port GND use power
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G0/GND"
quit -noprompt
