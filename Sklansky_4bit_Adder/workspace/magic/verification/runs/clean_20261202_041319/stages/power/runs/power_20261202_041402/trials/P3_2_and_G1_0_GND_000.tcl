# Experimental power tap: P3_2_and_G1_0/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3_2_and_G1_0/GND"
box values 466.220um 501.720um 466.780um 502.280um
paint metal1
box values 466.320um 501.820um 466.680um 502.180um
paint via1
box values 466.200um 501.700um 466.800um 502.300um
paint metal2
box values 466.300um 501.800um 466.700um 502.200um
paint via2
box values 466.160um 501.660um 466.840um 502.340um
paint metal3
box values 466.260um 501.760um 466.740um 502.240um
paint via3
box values 466.060um 501.560um 466.940um 502.440um
paint metal4
box values -250.380um 501.620um 466.880um 502.380um
paint metal4
box values -250.400um 501.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3_2_and_G1_0/GND"
quit -noprompt
