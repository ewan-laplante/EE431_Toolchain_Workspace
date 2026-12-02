# Experimental power tap: S2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S2/GND"
box values 475.670um 701.220um 476.230um 701.780um
paint metal1
box values 475.770um 701.320um 476.130um 701.680um
paint via1
box values 475.650um 701.200um 476.250um 701.800um
paint metal2
box values 475.750um 701.300um 476.150um 701.700um
paint via2
box values 475.610um 701.160um 476.290um 701.840um
paint metal3
box values 475.710um 701.260um 476.190um 701.740um
paint via3
box values 475.510um 701.060um 476.390um 701.940um
paint metal4
box values -250.380um 701.120um 476.330um 701.880um
paint metal4
box values -250.400um 701.100um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S2/GND"
quit -noprompt
