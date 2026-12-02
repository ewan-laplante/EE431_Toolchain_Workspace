# Experimental power tap: P1/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN P1/VDD"
box values 24.720um 538.720um 25.280um 539.280um
paint metal1
box values 24.820um 538.820um 25.180um 539.180um
paint via1
box values 24.700um 538.700um 25.300um 539.300um
paint metal2
box values 24.800um 538.800um 25.200um 539.200um
paint via2
box values 24.660um 538.660um 25.340um 539.340um
paint metal3
box values 24.760um 538.760um 25.240um 539.240um
paint via3
box values 24.560um 538.560um 25.440um 539.440um
paint metal4
box values 24.620um 538.620um 980.380um 539.380um
paint metal4
box values 979.600um 538.600um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED P1/VDD"
quit -noprompt
