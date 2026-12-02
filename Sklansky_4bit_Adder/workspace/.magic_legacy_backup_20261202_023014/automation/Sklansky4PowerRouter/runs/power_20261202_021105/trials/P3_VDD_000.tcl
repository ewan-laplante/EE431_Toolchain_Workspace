# Experimental power tap: P3/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P3/VDD"
box values 24.720um 138.720um 25.280um 139.280um
paint metal1
box values 24.820um 138.820um 25.180um 139.180um
paint via1
box values 24.700um 138.700um 25.300um 139.300um
paint metal2
box values 24.800um 138.800um 25.200um 139.200um
paint via2
box values 24.660um 138.660um 25.340um 139.340um
paint metal3
box values 24.760um 138.760um 25.240um 139.240um
paint via3
box values 24.560um 138.560um 25.440um 139.440um
paint metal4
box values 24.620um 138.620um 980.380um 139.380um
paint metal4
box values 979.600um 138.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P3/VDD"
quit -noprompt
