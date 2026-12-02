# Experimental power tap: P3_and_G2/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3_and_G2/VDD"
box values 168.720um 316.720um 169.280um 317.280um
paint metal1
box values 168.820um 316.820um 169.180um 317.180um
paint via1
box values 168.700um 316.700um 169.300um 317.300um
paint metal2
box values 168.800um 316.800um 169.200um 317.200um
paint via2
box values 168.660um 316.660um 169.340um 317.340um
paint metal3
box values 168.760um 316.760um 169.240um 317.240um
paint via3
box values 168.560um 316.560um 169.440um 317.440um
paint metal4
box values 168.620um 316.620um 980.380um 317.380um
paint metal4
box values 979.600um 316.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3_and_G2/VDD"
quit -noprompt
