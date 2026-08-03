import type { ChangeTopologyVisualization } from '../types';

interface ChangeTopologyGraphProps {
  visualization: ChangeTopologyVisualization;
  key?: string;
}

function nodeY(index: number, count: number, height: number) {
  return count <= 1 ? height / 2 : 48 + (index * (height - 96)) / (count - 1);
}

export function ChangeTopologyGraph({ visualization }: ChangeTopologyGraphProps) {
  const directories = visualization.nodes.filter((node) => node.kind === 'directory');
  const files = visualization.nodes.filter((node) => node.kind === 'file');
  const height = Math.max(220, Math.max(directories.length, files.length) * 58 + 36);
  const positions = new Map<string, { x: number; y: number }>();
  directories.forEach((node, index) => positions.set(node.id, { x: 150, y: nodeY(index, directories.length, height) }));
  files.forEach((node, index) => positions.set(node.id, { x: 750, y: nodeY(index, files.length, height) }));

  return (
    <section className="change-topology" aria-labelledby={`${visualization.id}-title`}>
      <div className="change-topology__heading">
        <div>
          <span className="eyebrow">Rendered visualization</span>
          <h3 id={`${visualization.id}-title`}>{visualization.title}</h3>
        </div>
        <span className="mono">{files.length} files · {visualization.edges.length} links</span>
      </div>
      <p className="change-topology__description">{visualization.description}</p>
      <div className="change-topology__canvas">
        <svg viewBox={`0 0 900 ${height}`} role="img" aria-label="Changed files grouped by directory">
          <text className="change-topology__axis" x="150" y="22" textAnchor="middle">DIRECTORIES</text>
          <text className="change-topology__axis" x="750" y="22" textAnchor="middle">CHANGED FILES</text>
          {visualization.edges.map((edge) => {
            const source = positions.get(edge.source);
            const target = positions.get(edge.target);
            if (!source || !target) return null;
            return <line className="change-topology__edge" key={`${edge.source}-${edge.target}`} strokeWidth={Math.min(6, 1 + edge.weight / 20)} x1={source.x + 18} x2={target.x - 18} y1={source.y} y2={target.y} />;
          })}
          {directories.map((node) => {
            const point = positions.get(node.id);
            if (!point) return null;
            return (
              <g key={node.id} className="change-topology__node change-topology__node--directory">
                <title>{node.label}: {node.weight} changed lines</title>
                <circle cx={point.x} cy={point.y} r={Math.min(24, 14 + node.weight / 24)} />
                <text x={point.x} y={point.y + 4} textAnchor="middle">{node.label === '(root)' ? '/' : 'DIR'}</text>
                <text className="change-topology__label" x={point.x - 30} y={point.y + 38} textAnchor="middle">{node.label}</text>
              </g>
            );
          })}
          {files.map((node) => {
            const point = positions.get(node.id);
            if (!point) return null;
            return (
              <g key={node.id} className="change-topology__node change-topology__node--file">
                <title>{node.path}: +{node.additions} / -{node.deletions}</title>
                <circle cx={point.x} cy={point.y} r={Math.min(20, 8 + node.weight / 28)} />
                <text x={point.x} y={point.y + 4} textAnchor="middle">FILE</text>
                <text className="change-topology__label" x={point.x + 30} y={point.y + 4}>{node.path}</text>
              </g>
            );
          })}
        </svg>
      </div>
      {visualization.truncated && <p className="availability-note">The evidence input was bounded; this graph may omit files outside the captured limit.</p>}
    </section>
  );
}
