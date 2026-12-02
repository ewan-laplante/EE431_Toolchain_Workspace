# Experimental power tap: G2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G2/GND"
box values 16.220um 201.720um 16.780um 202.280um
paint metal1
box values 16.320um 201.820um 16.680um 202.180um
paint via1
box values 16.200um 201.700um 16.800um 202.300um
paint metal2
box values 16.300um 201.800um 16.700um 202.200um
paint via2
box values 16.160um 201.660um 16.840um 202.340um
paint metal3
box values 16.260um 201.760um 16.740um 202.240um
paint via3
box values 16.060um 201.560um 16.940um 202.440um
paint metal4
box values -250.380um 201.620um 16.880um 202.380um
paint metal4
box values -250.400um 201.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G2/GND"
quit -noprompt
