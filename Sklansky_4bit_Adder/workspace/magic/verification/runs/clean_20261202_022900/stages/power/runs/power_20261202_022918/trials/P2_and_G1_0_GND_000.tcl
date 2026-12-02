# Experimental power tap: P2_and_G1_0/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P2_and_G1_0/GND"
box values 466.220um 601.720um 466.780um 602.280um
paint metal1
box values 466.320um 601.820um 466.680um 602.180um
paint via1
box values 466.200um 601.700um 466.800um 602.300um
paint metal2
box values 466.300um 601.800um 466.700um 602.200um
paint via2
box values 466.160um 601.660um 466.840um 602.340um
paint metal3
box values 466.260um 601.760um 466.740um 602.240um
paint via3
box values 466.060um 601.560um 466.940um 602.440um
paint metal4
box values -250.380um 601.620um 466.880um 602.380um
paint metal4
box values -250.400um 601.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P2_and_G1_0/GND"
quit -noprompt
