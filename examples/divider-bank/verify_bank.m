% Ideal 5 V supply, common ground, and open-circuit outputs.
% Each divider has R1 from the supply to its output and R2 to ground.
items = readtable(getenv('CIRCUIT_BRIDGE_INSTANCES'), 'TextType','string');
items = items(items.fit == "install",:);
upper = sortrows(items(endsWith(items.reference,"/R1"),:), "reference");
lower = sortrows(items(endsWith(items.reference,"/R2"),:), "reference");
assert(height(upper)*2 == height(items) && isequal(extractBefore(upper.reference,"/R1"), ...
    extractBefore(lower.reference,"/R2")), 'Incomplete or unexpected divider topology');
r1 = upper.value;
r2 = lower.value;
assert(all(isfinite(r1) & r1 > 0 & isfinite(r2) & r2 > 0), 'Invalid resistance');
vin = 5;
tolerance = 0.01;
nominal = solveBank(vin, r1, r2);
low = solveBank(vin, r1*(1+tolerance), r2*(1-tolerance));
high = solveBank(vin, r1*(1-tolerance), r2*(1+tolerance));
scalar = @(v,u) struct('value',v,'unit',u);
results = struct('channels',scalar(numel(nominal),'count'), ...
    'nominal_low',scalar(min(nominal),'V'), 'nominal_high',scalar(max(nominal),'V'), ...
    'worst_low',scalar(min(low),'V'), 'worst_high',scalar(max(high),'V'), ...
    'supply_current',scalar(sum((vin-nominal)./r1),'A'));
fid = fopen(getenv('CIRCUIT_BRIDGE_MEASUREMENTS'),'wt');
assert(fid >= 0, 'Cannot write case measurements');
fprintf(fid,'%s',jsonencode(results)); fclose(fid);

function voltage = solveBank(vin, r1, r2)
    count = numel(r1);
    conductance = spdiags(1./r1 + 1./r2, 0, count, count);
    voltage = conductance \ (vin./r1);
end
