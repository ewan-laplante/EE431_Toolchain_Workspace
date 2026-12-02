# Experimental power tap: G0/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G0/VDD"
box values 18.720um 616.720um 19.280um 617.280um
paint metal1
box values 18.820um 616.820um 19.180um 617.180um
paint via1
box values 18.700um 616.700um 19.300um 617.300um
paint metal2
box values 18.800um 616.800um 19.200um 617.200um
paint via2
box values 18.660um 616.660um 19.340um 617.340um
paint metal3
box values 18.760um 616.760um 19.240um 617.240um
paint via3
box values 18.560um 616.560um 19.440um 617.440um
paint metal4
box values 18.620um 616.620um 980.380um 617.380um
paint metal4
box values 979.600um 616.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
box values 979.900um 909.900um 980.100um 910.100um
label VDD center metal4
port VDD make 14 e
port VDD class power
port VDD use power
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G0/VDD"
quit -noprompt
