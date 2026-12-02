# Experimental power tap: P2/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P2/VDD"
box values 24.720um 338.720um 25.280um 339.280um
paint metal1
box values 24.820um 338.820um 25.180um 339.180um
paint via1
box values 24.700um 338.700um 25.300um 339.300um
paint metal2
box values 24.800um 338.800um 25.200um 339.200um
paint via2
box values 24.660um 338.660um 25.340um 339.340um
paint metal3
box values 24.760um 338.760um 25.240um 339.240um
paint via3
box values 24.560um 338.560um 25.440um 339.440um
paint metal4
box values 24.620um 338.620um 980.380um 339.380um
paint metal4
box values 979.600um 338.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P2/VDD"
quit -noprompt
