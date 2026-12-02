# Experimental power tap: G3_0/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G3_0/GND"
box values 633.070um 601.720um 633.630um 602.280um
paint metal1
box values 633.170um 601.820um 633.530um 602.180um
paint via1
box values 633.050um 601.700um 633.650um 602.300um
paint metal2
box values 633.150um 601.800um 633.550um 602.200um
paint via2
box values 633.010um 601.660um 633.690um 602.340um
paint metal3
box values 633.110um 601.760um 633.590um 602.240um
paint via3
box values 632.910um 601.560um 633.790um 602.440um
paint metal4
box values -250.380um 601.620um 633.730um 602.380um
paint metal4
box values -250.400um 601.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G3_0/GND"
quit -noprompt
