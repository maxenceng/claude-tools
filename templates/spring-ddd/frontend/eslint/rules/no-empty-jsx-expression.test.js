import { RuleTester } from 'eslint'
import rule from './no-empty-jsx-expression.js'
import './rule-tester.js'

const tester = new RuleTester({
  languageOptions: { parserOptions: { ecmaFeatures: { jsx: true } } },
  linterOptions: { reportUnusedDisableDirectives: 'off' },
})

tester.run('no-empty-jsx-expression', rule, {
  valid: [
    'const view = <div>{x}</div>',
    'const view = (\n  <div>\n    {/* eslint-disable-next-line no-console -- why it is needed */}\n    <span id="a" />\n  </div>\n)',
  ],
  invalid: [
    { code: 'const view = <div>{}</div>', errors: [{ messageId: 'empty' }] },
    { code: 'const view = <>{ }</>', errors: [{ messageId: 'empty' }] },
  ],
})
