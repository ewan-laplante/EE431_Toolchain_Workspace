# Experimental power tap: S0/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S0/GND"
box values 25.220um 701.220um 25.780um 701.780um
paint metal1
box values 25.320um 701.320um 25.680um 701.680um
paint via1
box values 25.200um 701.200um 25.800um 701.800um
paint metal2
box values 25.300um 701.300um 25.700um 701.700um
paint via2
box values 25.160um 701.160um 25.840um 701.840um
paint metal3
box values 25.260um 701.260um 25.740um 701.740um
paint via3
box values 25.060um 701.060um 25.940um 701.940um
paint metal4
box values -250.380um 701.120um 25.880um 701.880um
paint metal4
box values -250.400um 701.100um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S0/GND"
quit -noprompt
