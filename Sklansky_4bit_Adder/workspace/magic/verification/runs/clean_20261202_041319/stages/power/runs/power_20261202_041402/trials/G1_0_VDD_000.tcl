# Experimental power tap: G1_0/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G1_0/VDD"
box values 309.600um 729.530um 310.160um 730.090um
paint metal1
box values 309.700um 729.630um 310.060um 729.990um
paint via1
box values 309.580um 729.510um 310.180um 730.110um
paint metal2
box values 309.680um 729.610um 310.080um 730.010um
paint via2
box values 309.540um 729.470um 310.220um 730.150um
paint metal3
box values 309.640um 729.570um 310.120um 730.050um
paint via3
box values 309.440um 729.370um 310.320um 730.250um
paint metal4
box values 309.500um 729.430um 980.380um 730.190um
paint metal4
box values 979.600um 729.410um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G1_0/VDD"
quit -noprompt
