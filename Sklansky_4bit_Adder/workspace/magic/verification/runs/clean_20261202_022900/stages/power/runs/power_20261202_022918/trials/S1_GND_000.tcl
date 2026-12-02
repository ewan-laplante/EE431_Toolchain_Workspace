# Experimental power tap: S1/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S1/GND"
box values 175.220um 701.220um 175.780um 701.780um
paint metal1
box values 175.320um 701.320um 175.680um 701.680um
paint via1
box values 175.200um 701.200um 175.800um 701.800um
paint metal2
box values 175.300um 701.300um 175.700um 701.700um
paint via2
box values 175.160um 701.160um 175.840um 701.840um
paint metal3
box values 175.260um 701.260um 175.740um 701.740um
paint via3
box values 175.060um 701.060um 175.940um 701.940um
paint metal4
box values -250.380um 701.120um 175.880um 701.880um
paint metal4
box values -250.400um 701.100um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S1/GND"
quit -noprompt
