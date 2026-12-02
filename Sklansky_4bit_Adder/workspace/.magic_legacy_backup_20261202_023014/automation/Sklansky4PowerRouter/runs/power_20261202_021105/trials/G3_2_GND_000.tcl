# Experimental power tap: G3_2/GND
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G3_2/GND"
box values 333.070um 501.720um 333.630um 502.280um
paint metal1
box values 333.170um 501.820um 333.530um 502.180um
paint via1
box values 333.050um 501.700um 333.650um 502.300um
paint metal2
box values 333.150um 501.800um 333.550um 502.200um
paint via2
box values 333.010um 501.660um 333.690um 502.340um
paint metal3
box values 333.110um 501.760um 333.590um 502.240um
paint via3
box values 332.910um 501.560um 333.790um 502.440um
paint metal4
box values -250.380um 501.620um 333.730um 502.380um
paint metal4
box values -250.400um 501.600um -249.600um 935.400um
paint metal4
box values -250.850um 934.150um -249.150um 935.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G3_2/GND"
quit -noprompt
