# Experimental power tap: S2/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN S2/VDD"
box values 474.720um 738.720um 475.280um 739.280um
paint metal1
box values 474.820um 738.820um 475.180um 739.180um
paint via1
box values 474.700um 738.700um 475.300um 739.300um
paint metal2
box values 474.800um 738.800um 475.200um 739.200um
paint via2
box values 474.660um 738.660um 475.340um 739.340um
paint metal3
box values 474.760um 738.760um 475.240um 739.240um
paint via3
box values 474.560um 738.560um 475.440um 739.440um
paint metal4
box values 474.620um 738.620um 980.380um 739.380um
paint metal4
box values 979.600um 738.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED S2/VDD"
quit -noprompt
