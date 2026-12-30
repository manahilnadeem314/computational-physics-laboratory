% Time Dilation & Clock Comparator
% Numerical companion to the browser visualization.
% Schwarzschild radius units: r_s = 1.

clear; clc;

duration = 30.0;      % simulation duration in seconds
dt = 0.02;            % integration step in seconds
radius = 2.0;         % initial radius, measured in r_s
speed = 1.0;          % coordinate-time multiplier
mode = "hover";       % "hover" or "infall"

n = floor(duration / dt) + 1;
elapsed = zeros(n,1);
coordinateTime = zeros(n,1);
properTime = zeros(n,1);
radiusHistory = zeros(n,1);
rateHistory = zeros(n,1);
lag = zeros(n,1);

r = radius; t = 0; tau = 0;
for k = 1:n
    elapsed(k) = (k-1)*dt;
    g = max(0, 1 - 1/max(1.001,r));
    if mode == "hover"
        rate = sqrt(g);
    else
        % Radial geodesic released from rest at infinity:
        % d(tau)/dt = 1 - r_s/r in Schwarzschild coordinates.
        rate = max(0.015,g);
    end

    coordinateTime(k) = t;
    properTime(k) = tau;
    radiusHistory(k) = r;
    rateHistory(k) = rate;
    lag(k) = max(0,t-tau);

    if k < n
        coordinateStep = dt*speed;
        t = t + coordinateStep;
        tau = tau + coordinateStep*rate;
        if mode == "infall"
            slowdown = max(0.06, 1 - 1/max(1.005,r));
            r = max(1.02, r - coordinateStep*0.55*sqrt(slowdown));
        end
    end
end

results = table(elapsed,coordinateTime,properTime,radiusHistory,rateHistory,lag, ...
    'VariableNames',{'ElapsedWall_s','CoordinateTime_s','ProperTime_s', ...
    'Radius_over_rs','Dtau_over_Dt','ClockLag_s'});
writetable(results,'time_dilation_output.csv');

figure('Name','Time Dilation & Clock Comparator','Color','w');
tiledlayout(2,1);
nexttile;
plot(coordinateTime,coordinateTime,'k--','LineWidth',1.2); hold on;
plot(coordinateTime,properTime,'LineWidth',1.8);
xlabel('Distant coordinate time (s)'); ylabel('Clock reading (s)');
legend('Distant reference clock','Probe clock','Location','northwest');
title('Accumulated clock readings'); grid on;

nexttile;
yyaxis left;
plot(elapsed,radiusHistory,'LineWidth',1.7);
ylabel('Probe radius (r_s)');
yyaxis right;
plot(elapsed,rateHistory,'LineWidth',1.7);
ylabel('d\tau/dt');
xlabel('Elapsed simulation time (s)');
title('Probe trajectory and instantaneous clock rate'); grid on;

fprintf('Final coordinate time: %.4f s\n',coordinateTime(end));
fprintf('Final probe proper time: %.4f s\n',properTime(end));
fprintf('Final radius: %.4f r_s\n',radiusHistory(end));
