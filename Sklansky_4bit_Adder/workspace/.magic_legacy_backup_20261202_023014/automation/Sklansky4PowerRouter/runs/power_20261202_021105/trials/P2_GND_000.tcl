# Experimental power tap: P2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P2/GND"
box values 25.220um 301.220um 25.780um 301.780um
paint metal1
box values 25.320um 301.320um 25.680um 301.680um
paint via1
box values 25.200um 301.200um 25.800um 301.800um
paint metal2
box values 25.300um 301.300um 25.700um 301.700um
paint via2
box values 25.160um 301.160um 25.840um 301.840um
paint metal3
box values 25.260um 301.260um 25.740um 301.740um
paint via3
box values 25.060um 301.060um 25.940um 301.940um
paint metal4
box values -250.380um 301.120um 25.880um 301.880um
paint metal4
box values -250.400um 301.100um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P2/GND"
quit -noprompt
