# Experimental power tap: G3/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G3/GND"
box values 16.220um 1.720um 16.780um 2.280um
paint metal1
box values 16.320um 1.820um 16.680um 2.180um
paint via1
box values 16.200um 1.700um 16.800um 2.300um
paint metal2
box values 16.300um 1.800um 16.700um 2.200um
paint via2
box values 16.160um 1.660um 16.840um 2.340um
paint metal3
box values 16.260um 1.760um 16.740um 2.240um
paint via3
box values 16.060um 1.560um 16.940um 2.440um
paint metal4
box values -250.380um 1.620um 16.880um 2.380um
paint metal4
box values -250.400um 1.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G3/GND"
quit -noprompt
