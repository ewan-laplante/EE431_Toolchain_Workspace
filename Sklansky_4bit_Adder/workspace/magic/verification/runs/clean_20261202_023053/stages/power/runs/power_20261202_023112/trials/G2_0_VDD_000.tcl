# Experimental power tap: G2_0/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G2_0/VDD"
box values 609.600um 729.530um 610.160um 730.090um
paint metal1
box values 609.700um 729.630um 610.060um 729.990um
paint via1
box values 609.580um 729.510um 610.180um 730.110um
paint metal2
box values 609.680um 729.610um 610.080um 730.010um
paint via2
box values 609.540um 729.470um 610.220um 730.150um
paint metal3
box values 609.640um 729.570um 610.120um 730.050um
paint via3
box values 609.440um 729.370um 610.320um 730.250um
paint metal4
box values 609.500um 729.430um 980.380um 730.190um
paint metal4
box values 979.600um 729.410um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G2_0/VDD"
quit -noprompt
