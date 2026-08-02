import { CircleHelp, Clock3, Layers3, Settings, X } from 'lucide-react';
import { PACKS } from '../app/packCatalog';

interface NavigationRailProps {
  activeRoute: string;
  mobileOpen: boolean;
  onNavigate: (route: string) => void;
  onClose: () => void;
}

const LANE_LABELS = [
  'Change Intelligence',
  'Quality Evidence',
  'Maintainability',
  'Protection & Operations',
  'Readiness',
];

export function NavigationRail({
  activeRoute,
  mobileOpen,
  onNavigate,
  onClose,
}: NavigationRailProps) {
  const navigate = (route: string) => {
    onNavigate(route);
    onClose();
  };

  return (
    <aside className="navigation-rail" data-open={mobileOpen}>
      <div className="brand-row">
        <button className="brand" onClick={() => navigate('/overview')}>
          <span aria-hidden="true">OP</span>
          <strong>Review Studio</strong>
        </button>
        <button className="icon-button navigation-rail__close" onClick={onClose} aria-label="Close navigation">
          <X aria-hidden="true" />
        </button>
      </div>
      <nav aria-label="Primary navigation">
        <button
          className="nav-item nav-item--primary"
          data-active={activeRoute === '/overview'}
          onClick={() => navigate('/overview')}
        >
          <Layers3 aria-hidden="true" /> Overview
        </button>
        {LANE_LABELS.map((laneName, laneIndex) => (
          <div className="nav-group" key={laneName}>
            <p>0{laneIndex + 1} · {laneName}</p>
            {PACKS.filter((pack) => pack.laneNumber === laneIndex + 1).map((pack) => (
              <button
                className="nav-item"
                data-active={activeRoute === pack.route}
                key={pack.route}
                onClick={() => navigate(pack.route)}
              >
                <span>{pack.number}</span> {pack.name}
              </button>
            ))}
          </div>
        ))}
        <div className="nav-group">
          <p>Workspace</p>
          <button className="nav-item" data-active={activeRoute === '/history'} onClick={() => navigate('/history')}>
            <Clock3 aria-hidden="true" /> History
          </button>
          <button className="nav-item" data-active={activeRoute === '/help'} onClick={() => navigate('/help')}>
            <CircleHelp aria-hidden="true" /> Help
          </button>
          <button className="nav-item" data-active={activeRoute === '/settings'} onClick={() => navigate('/settings')}>
            <Settings aria-hidden="true" /> Settings
          </button>
        </div>
      </nav>
    </aside>
  );
}
