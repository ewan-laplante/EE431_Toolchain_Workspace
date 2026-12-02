# Experimental power tap: P3_2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3_2/GND"
box values 166.220um 401.720um 166.780um 402.280um
paint metal1
box values 166.320um 401.820um 166.680um 402.180um
paint via1
box values 166.200um 401.700um 166.800um 402.300um
paint metal2
box values 166.300um 401.800um 166.700um 402.200um
paint via2
box values 166.160um 401.660um 166.840um 402.340um
paint metal3
box values 166.260um 401.760um 166.740um 402.240um
paint via3
box values 166.060um 401.560um 166.940um 402.440um
paint metal4
box values -250.380um 401.620um 166.880um 402.380um
paint metal4
box values -250.400um 401.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3_2/GND"
quit -noprompt
