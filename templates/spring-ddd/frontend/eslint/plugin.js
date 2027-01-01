import noEmptyJsxExpression from './rules/no-empty-jsx-expression.js'
import noLiteralCopy from './rules/no-literal-copy.js'

export default {
  meta: { name: 'local' },
  rules: {
    'no-empty-jsx-expression': noEmptyJsxExpression,
    'no-literal-copy': noLiteralCopy,
  },
}
