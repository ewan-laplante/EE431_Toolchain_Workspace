# Experimental power tap: G1_0/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G1_0/GND"
box values 333.070um 701.720um 333.630um 702.280um
paint metal1
box values 333.170um 701.820um 333.530um 702.180um
paint via1
box values 333.050um 701.700um 333.650um 702.300um
paint metal2
box values 333.150um 701.800um 333.550um 702.200um
paint via2
box values 333.010um 701.660um 333.690um 702.340um
paint metal3
box values 333.110um 701.760um 333.590um 702.240um
paint via3
box values 332.910um 701.560um 333.790um 702.440um
paint metal4
box values -250.380um 701.620um 333.730um 702.380um
paint metal4
box values -250.400um 701.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G1_0/GND"
quit -noprompt
