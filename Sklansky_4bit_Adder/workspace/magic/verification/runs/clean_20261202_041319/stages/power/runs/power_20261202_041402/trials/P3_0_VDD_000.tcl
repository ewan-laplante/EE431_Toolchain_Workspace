# Experimental power tap: P3_0/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3_0/VDD"
box values 318.720um 616.720um 319.280um 617.280um
paint metal1
box values 318.820um 616.820um 319.180um 617.180um
paint via1
box values 318.700um 616.700um 319.300um 617.300um
paint metal2
box values 318.800um 616.800um 319.200um 617.200um
paint via2
box values 318.660um 616.660um 319.340um 617.340um
paint metal3
box values 318.760um 616.760um 319.240um 617.240um
paint via3
box values 318.560um 616.560um 319.440um 617.440um
paint metal4
box values 318.620um 616.620um 980.380um 617.380um
paint metal4
box values 979.600um 616.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3_0/VDD"
quit -noprompt
