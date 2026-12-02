# Experimental power tap: S2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S2/GND"
box values 475.220um 701.220um 475.780um 701.780um
paint metal1
box values 475.320um 701.320um 475.680um 701.680um
paint via1
box values 475.200um 701.200um 475.800um 701.800um
paint metal2
box values 475.300um 701.300um 475.700um 701.700um
paint via2
box values 475.160um 701.160um 475.840um 701.840um
paint metal3
box values 475.260um 701.260um 475.740um 701.740um
paint via3
box values 475.060um 701.060um 475.940um 701.940um
paint metal4
box values -250.380um 701.120um 475.880um 701.880um
paint metal4
box values -250.400um 701.100um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S2/GND"
quit -noprompt
