import ReactMarkdown from "react-markdown";

// NOTE: react-markdown does not render raw HTML by default (XSS-safe).
// Styling is inline via tailwind classes since @tailwindcss/typography is not installed.
const components = {
  h1: (props) => <h1 className="text-lg font-bold mt-3 mb-2 text-gray-900 dark:text-white" {...props} />,
  h2: (props) => <h2 className="text-base font-bold mt-3 mb-2 text-gray-900 dark:text-white" {...props} />,
  h3: (props) => <h3 className="text-sm font-bold mt-2 mb-1 text-gray-900 dark:text-white" {...props} />,
  p: (props) => <p className="mb-2" {...props} />,
  ul: (props) => <ul className="list-disc list-inside mb-2 space-y-1" {...props} />,
  ol: (props) => <ol className="list-decimal list-inside mb-2 space-y-1" {...props} />,
  li: (props) => <li className="ml-2" {...props} />,
  strong: (props) => <strong className="font-semibold text-gray-900 dark:text-white" {...props} />,
  em: (props) => <em className="italic" {...props} />,
  blockquote: (props) => (
    <blockquote className="border-l-4 border-indigo-300 dark:border-indigo-700 pl-3 italic text-gray-600 dark:text-gray-400 mb-2" {...props} />
  ),
  code: ({ className, children, ...props }) => {
    // react-markdown v9+ removed the `inline` prop. Detect block code by
    // language class or presence of a newline.
    const isBlock =
      /language-/.test(className || "") || String(children).includes("\n");
    return isBlock ? (
      <code className="block p-3 bg-gray-100 dark:bg-gray-900 rounded-lg text-xs font-mono overflow-x-auto mb-2" {...props}>{children}</code>
    ) : (
      <code className="px-1 py-0.5 bg-gray-100 dark:bg-gray-700 rounded text-xs font-mono" {...props}>{children}</code>
    );
  },
  pre: (props) => <pre className="mb-2" {...props} />,
  a: (props) => <a className="text-indigo-600 dark:text-indigo-400 underline" target="_blank" rel="noopener noreferrer" {...props} />,
};

export function MarkdownView({ children }) {
  return (
    <div className="text-sm text-gray-700 dark:text-gray-300 leading-relaxed">
      <ReactMarkdown components={components}>{children}</ReactMarkdown>
    </div>
  );
}
