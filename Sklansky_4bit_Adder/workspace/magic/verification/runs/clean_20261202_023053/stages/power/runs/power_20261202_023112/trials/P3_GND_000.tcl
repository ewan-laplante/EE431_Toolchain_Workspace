# Experimental power tap: P3/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3/GND"
box values 25.220um 101.220um 25.780um 101.780um
paint metal1
box values 25.320um 101.320um 25.680um 101.680um
paint via1
box values 25.200um 101.200um 25.800um 101.800um
paint metal2
box values 25.300um 101.300um 25.700um 101.700um
paint via2
box values 25.160um 101.160um 25.840um 101.840um
paint metal3
box values 25.260um 101.260um 25.740um 101.740um
paint via3
box values 25.060um 101.060um 25.940um 101.940um
paint metal4
box values -250.380um 101.120um 25.880um 101.880um
paint metal4
box values -250.400um 101.100um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3/GND"
quit -noprompt
