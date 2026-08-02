import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const requireFromReviewStudio = createRequire(resolve(dirname(fileURLToPath(import.meta.url)), '..', 'package.json'));
const ts = requireFromReviewStudio('typescript');

const branchKinds = new Set([
  ts.SyntaxKind.IfStatement,
  ts.SyntaxKind.ForStatement,
  ts.SyntaxKind.ForInStatement,
  ts.SyntaxKind.ForOfStatement,
  ts.SyntaxKind.WhileStatement,
  ts.SyntaxKind.DoStatement,
  ts.SyntaxKind.CaseClause,
  ts.SyntaxKind.CatchClause,
  ts.SyntaxKind.ConditionalExpression,
]);

function hasExportModifier(node) {
  return Boolean(node.modifiers?.some((modifier) => modifier.kind === ts.SyntaxKind.ExportKeyword));
}

function isDocumented(source, node) {
  return ts.getJSDocCommentsAndTags(node).length > 0
    || source.getFullText().slice(0, node.getStart(source)).trimEnd().endsWith('*/');
}

function complexity(node) {
  let score = 1;
  function visit(child) {
    if (branchKinds.has(child.kind)) score += 1;
    ts.forEachChild(child, visit);
  }
  ts.forEachChild(node, visit);
  return score;
}

function declarationName(node) {
  if (node.name && ts.isIdentifier(node.name)) return node.name.text;
  return null;
}

function parse(path) {
  const content = readFileSync(resolve(process.cwd(), path), 'utf8');
  const kind = path.endsWith('.tsx') || path.endsWith('.jsx')
    ? ts.ScriptKind.TSX
    : path.endsWith('.js') || path.endsWith('.mjs')
      ? ts.ScriptKind.JS
      : ts.ScriptKind.TS;
  const source = ts.createSourceFile(path, content, ts.ScriptTarget.Latest, true, kind);
  return { path, source };
}

const paths = process.argv.slice(2);
const parsed = paths.map(parse);
const identifiers = new Map();
for (const { source } of parsed) {
  function countIdentifiers(node) {
    if (ts.isIdentifier(node)) {
      identifiers.set(node.text, (identifiers.get(node.text) ?? 0) + 1);
    }
    ts.forEachChild(node, countIdentifiers);
  }
  countIdentifiers(source);
}

function analyze({ path, source }) {
  const symbols = [];
  const typeEscapes = [];

  function recordTypeEscape(node, kind) {
    const start = source.getLineAndCharacterOfPosition(node.getStart(source));
    typeEscapes.push({ kind, line: start.line + 1 });
  }

  function visit(node) {
    if (node.kind === ts.SyntaxKind.AnyKeyword) {
      recordTypeEscape(node, 'Explicit any');
    } else if (ts.isNonNullExpression(node)) {
      recordTypeEscape(node, 'Non-null assertion');
    } else if (
      (ts.isAsExpression(node) || ts.isTypeAssertionExpression(node))
      && node.type.kind !== ts.SyntaxKind.ConstKeyword
    ) {
      recordTypeEscape(node, 'Type assertion');
    }
    const supported = ts.isFunctionDeclaration(node)
      || ts.isClassDeclaration(node)
      || ts.isMethodDeclaration(node)
      || ts.isVariableStatement(node);
    if (supported) {
      if (ts.isVariableStatement(node)) {
        for (const declaration of node.declarationList.declarations) {
          if (!ts.isIdentifier(declaration.name)) continue;
          const start = source.getLineAndCharacterOfPosition(declaration.getStart(source));
          symbols.push({
            name: declaration.name.text,
            kind: 'variable',
            line: start.line + 1,
            complexity: declaration.initializer ? complexity(declaration.initializer) : 1,
            exported: hasExportModifier(node),
            documented: isDocumented(source, node),
          });
        }
      } else {
        const name = declarationName(node);
        if (name) {
          const start = source.getLineAndCharacterOfPosition(node.getStart(source));
          symbols.push({
            name,
            kind: ts.SyntaxKind[node.kind],
            line: start.line + 1,
            complexity: complexity(node),
            exported: hasExportModifier(node),
            documented: isDocumented(source, node),
          });
        }
      }
    }
    ts.forEachChild(node, visit);
  }

  visit(source);
  const scanner = ts.createScanner(
    ts.ScriptTarget.Latest,
    false,
    source.languageVariant,
    source.text,
  );
  for (let token = scanner.scan(); token !== ts.SyntaxKind.EndOfFileToken; token = scanner.scan()) {
    const isComment = token === ts.SyntaxKind.SingleLineCommentTrivia
      || token === ts.SyntaxKind.MultiLineCommentTrivia;
    const text = scanner.getTokenText();
    if (isComment && (text.includes('@ts-ignore') || text.includes('@ts-expect-error'))) {
      const start = source.getLineAndCharacterOfPosition(scanner.getTokenPos());
      typeEscapes.push({ kind: 'Type suppression', line: start.line + 1 });
    }
  }
  return {
    path,
    diagnostics: source.parseDiagnostics.map((diagnostic) => String(diagnostic.messageText)).slice(0, 20),
    typeEscapes,
    symbols: symbols.map((symbol) => ({
      ...symbol,
      references: identifiers.get(symbol.name) ?? 0,
    })),
  };
}

process.stdout.write(JSON.stringify({ files: parsed.map(analyze) }));
