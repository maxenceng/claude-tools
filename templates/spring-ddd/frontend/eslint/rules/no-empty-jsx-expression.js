export default {
  meta: {
    type: 'suggestion',
    docs: { description: 'No empty `{}` left behind in JSX.' },
    schema: [],
    messages: {
      empty: 'Empty expression in JSX: remove the `{}`.',
    },
  },
  create(context) {
    const { sourceCode } = context
    return {
      'JSXExpressionContainer > JSXEmptyExpression'(node) {
        if (sourceCode.getCommentsInside(node.parent).length === 0) {
          context.report({ node: node.parent, messageId: 'empty' })
        }
      },
    }
  },
}
