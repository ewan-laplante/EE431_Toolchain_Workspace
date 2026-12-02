# Experimental power tap: G3_0/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G3_0/VDD"
box values 609.600um 629.530um 610.160um 630.090um
paint metal1
box values 609.700um 629.630um 610.060um 629.990um
paint via1
box values 609.580um 629.510um 610.180um 630.110um
paint metal2
box values 609.680um 629.610um 610.080um 630.010um
paint via2
box values 609.540um 629.470um 610.220um 630.150um
paint metal3
box values 609.640um 629.570um 610.120um 630.050um
paint via3
box values 609.440um 629.370um 610.320um 630.250um
paint metal4
box values 609.500um 629.430um 980.380um 630.190um
paint metal4
box values 979.600um 629.410um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G3_0/VDD"
quit -noprompt
