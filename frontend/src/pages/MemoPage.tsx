import { useParams } from 'react-router-dom'
import Memo from '../components/chat/Memo'

/** Stand-alone research memo page (/memo/:runId): prints cleanly to PDF. */
export default function MemoPage() {
  const { runId = '' } = useParams()
  return (
    <div className="mx-auto max-w-4xl px-4 py-6 print:max-w-none print:p-0">
      <Memo runId={runId} />
    </div>
  )
}
