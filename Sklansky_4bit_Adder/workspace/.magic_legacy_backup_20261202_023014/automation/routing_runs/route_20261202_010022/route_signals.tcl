# Experimental inter-gate routing of the 4-bit Sklansky adder.
# DO NOT interpret DRC 0 as a LVS/electrical pass. No power or IO ports yet.
if {[file exists Sklansky_4bit_Routing_Candidate.mag]} {error "Candidate already exists"}
load Sklansky_4bit_Placed
select top cell
expand
box values -250um -250um 1100um 1050um
puts "ROUTER_START: Sklansky_4bit_Signal_Routes.net"
route netlist Sklansky_4bit_Signal_Routes
set result [catch {route} route_info]
puts "ROUTER_INFO: $route_info"
puts "ROUTER_ERROR_STATUS: $result"
if {$result != 0} {puts "ROUTER_FAILED"; quit -noprompt}
save Sklansky_4bit_Routing_Candidate
select top cell
expand
drc style drc(full)
drc catchup
set drc_count [drc list count total]
puts "ROUTING_DRC_ERRORS: $drc_count"
# Routing may silently leave unconnected nets. Do not print PASS here.
puts "MAGIC_ROUTE_ATTEMPT_FINISHED"
quit -noprompt
