# Experimental power tap: P3_2/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3_2/VDD"
box values 168.720um 416.720um 169.280um 417.280um
paint metal1
box values 168.820um 416.820um 169.180um 417.180um
paint via1
box values 168.700um 416.700um 169.300um 417.300um
paint metal2
box values 168.800um 416.800um 169.200um 417.200um
paint via2
box values 168.660um 416.660um 169.340um 417.340um
paint metal3
box values 168.760um 416.760um 169.240um 417.240um
paint via3
box values 168.560um 416.560um 169.440um 417.440um
paint metal4
box values 168.620um 416.620um 980.380um 417.380um
paint metal4
box values 979.600um 416.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3_2/VDD"
quit -noprompt
