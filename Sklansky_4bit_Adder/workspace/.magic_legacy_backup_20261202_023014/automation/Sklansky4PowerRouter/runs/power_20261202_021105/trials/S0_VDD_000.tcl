# Experimental power tap: S0/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S0/VDD"
box values 24.720um 738.720um 25.280um 739.280um
paint metal1
box values 24.820um 738.820um 25.180um 739.180um
paint via1
box values 24.700um 738.700um 25.300um 739.300um
paint metal2
box values 24.800um 738.800um 25.200um 739.200um
paint via2
box values 24.660um 738.660um 25.340um 739.340um
paint metal3
box values 24.760um 738.760um 25.240um 739.240um
paint via3
box values 24.560um 738.560um 25.440um 739.440um
paint metal4
box values 24.620um 738.620um 980.380um 739.380um
paint metal4
box values 979.600um 738.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S0/VDD"
quit -noprompt
