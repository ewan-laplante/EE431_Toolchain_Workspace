# Experimental power tap: G3/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G3/VDD"
box values 18.720um 16.720um 19.280um 17.280um
paint metal1
box values 18.820um 16.820um 19.180um 17.180um
paint via1
box values 18.700um 16.700um 19.300um 17.300um
paint metal2
box values 18.800um 16.800um 19.200um 17.200um
paint via2
box values 18.660um 16.660um 19.340um 17.340um
paint metal3
box values 18.760um 16.760um 19.240um 17.240um
paint via3
box values 18.560um 16.560um 19.440um 17.440um
paint metal4
box values 18.620um 16.620um 980.380um 17.380um
paint metal4
box values 979.600um 16.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G3/VDD"
quit -noprompt
