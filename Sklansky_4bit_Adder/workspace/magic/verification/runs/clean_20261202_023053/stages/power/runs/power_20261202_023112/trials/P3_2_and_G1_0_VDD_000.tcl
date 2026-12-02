# Experimental power tap: P3_2_and_G1_0/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3_2_and_G1_0/VDD"
box values 468.720um 516.720um 469.280um 517.280um
paint metal1
box values 468.820um 516.820um 469.180um 517.180um
paint via1
box values 468.700um 516.700um 469.300um 517.300um
paint metal2
box values 468.800um 516.800um 469.200um 517.200um
paint via2
box values 468.660um 516.660um 469.340um 517.340um
paint metal3
box values 468.760um 516.760um 469.240um 517.240um
paint via3
box values 468.560um 516.560um 469.440um 517.440um
paint metal4
box values 468.620um 516.620um 980.380um 517.380um
paint metal4
box values 979.600um 516.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3_2_and_G1_0/VDD"
quit -noprompt
