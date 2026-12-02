# Experimental power tap: G3_2/VDD
load Sklansky_4bit_Power_Routed
select top cell
puts "PWR_BEGIN G3_2/VDD"
box values 309.600um 529.530um 310.160um 530.090um
paint metal1
box values 309.700um 529.630um 310.060um 529.990um
paint via1
box values 309.580um 529.510um 310.180um 530.110um
paint metal2
box values 309.680um 529.610um 310.080um 530.010um
paint via2
box values 309.540um 529.470um 310.220um 530.150um
paint metal3
box values 309.640um 529.570um 310.120um 530.050um
paint via3
box values 309.440um 529.370um 310.320um 530.250um
paint metal4
box values 309.500um 529.430um 980.380um 530.190um
paint metal4
box values 979.600um 529.410um 980.400um 910.400um
paint metal4
box values 979.150um 909.150um 980.850um 910.850um
paint metal4
save Sklansky_4bit_Power_Candidate
puts "PWR_SAVED G3_2/VDD"
quit -noprompt
