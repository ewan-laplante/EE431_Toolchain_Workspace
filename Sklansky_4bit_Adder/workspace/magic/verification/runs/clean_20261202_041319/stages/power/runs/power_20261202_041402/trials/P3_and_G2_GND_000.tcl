# Experimental power tap: P3_and_G2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3_and_G2/GND"
box values 166.220um 301.720um 166.780um 302.280um
paint metal1
box values 166.320um 301.820um 166.680um 302.180um
paint via1
box values 166.200um 301.700um 166.800um 302.300um
paint metal2
box values 166.300um 301.800um 166.700um 302.200um
paint via2
box values 166.160um 301.660um 166.840um 302.340um
paint metal3
box values 166.260um 301.760um 166.740um 302.240um
paint via3
box values 166.060um 301.560um 166.940um 302.440um
paint metal4
box values -250.380um 301.620um 166.880um 302.380um
paint metal4
box values -250.400um 301.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3_and_G2/GND"
quit -noprompt
