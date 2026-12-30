% Elementary Spinning Black Hole — MATLAB visualisation
% Stylised 2D animation; not a numerical Kerr spacetime solution.
clear; close all; clc;
W = 1100; H = 720; cx = W/2; cy = H/2; R = min(W,H)*0.14;
spin = 0; rng(8042);
N = 190; sx = rand(N,1)*W; sy = rand(N,1)*H; sr = .6+1.2*rand(N,1);
phase = 2*pi*rand(N,1); speed = 1+3.5*rand(N,1); tint = rand(N,3);
fig = figure('Color','k','Name','Elementary Spinning Black Hole — MATLAB', ...
    'NumberTitle','off','MenuBar','none','ToolBar','none');
ax = axes(fig,'Color','k','Position',[0 0 1 1]); axis(ax,[0 W 0 H]); axis(ax,'off'); hold(ax,'on');
while ishandle(fig)
    cla(ax); hold(ax,'on');
    wave = .18+.82*((1+sin(spin*2+phase))/2).^1.8;
    dx=sx-cx; dy=sy-cy; dist=hypot(dx,dy); push=zeros(N,1);
    mask=dist>.8*R & dist<4.5*R; push(mask)=8*(1.45*R)./max(.9*R,dist(mask));
    x=sx+dx./max(1,dist).*push; y=sy+dy./max(1,dist).*push;
    C=[.57 .80 1.0; .47 .90 1.0; 1.0 .85 .57; .80 .65 1.0; .95 .96 1.0];
    for k=1:N
        col=C(mod(k-1,5)+1,:); scatter(ax,x(k),y(k),max(4,(sr(k)*2.4)^2),col,'filled', ...
            'MarkerFaceAlpha',min(.8,.15+.5*wave(k)),'MarkerEdgeAlpha',0);
    end
    % Rear disk arcs.
    for layer=0:7
        rr=R*(1.28+layer*.175);
        for seg=0:17
            a=spin*(1.35-layer*.085)+seg*2*pi/18+layer*.22;
            span=2*pi/18*(.55+.12*sin(layer*1.7+seg)); mid=a+span/2;
            if sin(mid)<0
                bright=(.25+.68*(.5+.5*cos(mid)))*(1-layer*.055);
                if layer<2, col=[.61 .88 1]; else, col=[.20 .58 1]; end
                plotArc(ax,cx,cy,rr,rr*.34,a,a+span,col, max(.5,bright*2.4));
            end
        end
    end
    % Halo and dark shadow.
    th=linspace(0,2*pi,400);
    plot(cx+R*1.24*cos(th),cy+R*1.24*.34*sin(th),'Color',[.12 .38 .72],'LineWidth',5);
    patch(cx+R*cos(th),cy+R*sin(th),'k','EdgeColor','none');
    plot(cx+R*1.02*cos(th),cy+R*1.02*sin(th),'Color',[.80 .94 1],'LineWidth',2.5);
    % Front disk arcs.
    for layer=0:7
        rr=R*(1.28+layer*.175);
        for seg=0:17
            a=spin*(1.35-layer*.085)+seg*2*pi/18+layer*.22;
            span=2*pi/18*(.55+.12*sin(layer*1.7+seg)); mid=a+span/2;
            if sin(mid)>=0
                bright=(.32+.65*(.5+.5*cos(mid)))*(1-layer*.05);
                if layer<2, col=[.68 .91 1]; else, col=[.20 .62 1]; end
                plotArc(ax,cx,cy,rr,rr*.34,a,a+span,col,max(.5,bright*2.6));
            end
        end
    end
    % Labels and leader lines.
    labels={ 'event horizon',cx,cy+R*2.0,cx,cy; ...
        'photon ring',cx-R*2.0,cy+R*1.55,cx-R*.72,cy+R*.7; ...
        'gravitational lensing halo',cx+R*1.75,cy+R*1.8,cx+R*.45,cy+R*.9; ...
        'accretion disk',cx+R*2.5,cy-R*.9,cx+R*1.7,cy-R*.1; ...
        'frame-dragging region',cx+R*1.95,cy-R*1.65,cx+R*.8,cy-R*.5};
    for k=1:size(labels,1)
        textLabel=labels{k,1}; tx=labels{k,2}; ty=labels{k,3}; axx=labels{k,4}; ayy=labels{k,5};
        plot([axx tx],[ayy ty],'Color',[.45 .72 .91],'LineWidth',.8);
        text(tx,ty,textLabel,'Color',[.88 .96 1],'FontSize',9,'FontWeight','bold');
    end
    xlim(ax,[0 W]); ylim(ax,[0 H]); drawnow limitrate;
    spin=spin+.035; pause(.025);
end

function plotArc(ax,cx,cy,rx,ry,a0,a1,col,lw)
    q=linspace(a0,a1,40); plot(ax,cx+rx*cos(q),cy+ry*sin(q),'Color',col,'LineWidth',lw);
end
