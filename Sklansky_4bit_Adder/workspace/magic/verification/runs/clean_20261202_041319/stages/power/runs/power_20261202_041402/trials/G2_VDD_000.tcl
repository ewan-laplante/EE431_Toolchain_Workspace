# Experimental power tap: G2/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G2/VDD"
box values 18.720um 216.720um 19.280um 217.280um
paint metal1
box values 18.820um 216.820um 19.180um 217.180um
paint via1
box values 18.700um 216.700um 19.300um 217.300um
paint metal2
box values 18.800um 216.800um 19.200um 217.200um
paint via2
box values 18.660um 216.660um 19.340um 217.340um
paint metal3
box values 18.760um 216.760um 19.240um 217.240um
paint via3
box values 18.560um 216.560um 19.440um 217.440um
paint metal4
box values 18.620um 216.620um 980.380um 217.380um
paint metal4
box values 979.600um 216.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G2/VDD"
quit -noprompt
