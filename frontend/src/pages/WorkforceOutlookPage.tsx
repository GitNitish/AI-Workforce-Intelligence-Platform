import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  getAnalyticsData,
  type AnalyticsData,
} from '../services/analytics'

function formatPercentage(value: number): string {
  return `${value.toFixed(1)}%`
}

function WorkforceOutlookPage() {
  const [data, setData] = useState<AnalyticsData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    async function loadAnalytics() {
      try {
        setLoading(true)
        setError(null)

        const analyticsData = await getAnalyticsData()

        if (!cancelled) {
          setData(analyticsData)
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load workforce outlook data.',
          )
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    void loadAnalytics()

    return () => {
      cancelled = true
    }
  }, [])

  if (loading) {
    return (
      <section>
        <div className="analytics-detail-back">
          <Link to="/analytics">
            ← Back to Executive Analytics
          </Link>
        </div>

        <h2>Workforce Outlook</h2>
        <p>
          Current capacity and workforce demand across upcoming months.
        </p>

        <div className="loading-message">
          Loading workforce outlook...
        </div>
      </section>
    )
  }

  if (error) {
    return (
      <section>
        <div className="analytics-detail-back">
          <Link to="/analytics">
            ← Back to Executive Analytics
          </Link>
        </div>

        <h2>Workforce Outlook</h2>
        <p>
          Current capacity and workforce demand across upcoming months.
        </p>

        <div className="error-message">
          {error}
        </div>
      </section>
    )
  }

  if (!data) {
    return (
      <section>
        <div className="analytics-detail-back">
          <Link to="/analytics">
            ← Back to Executive Analytics
          </Link>
        </div>

        <h2>Workforce Outlook</h2>
        <p>
          Current capacity and workforce demand across upcoming months.
        </p>

        <div className="empty-message">
          No workforce outlook data is available.
        </div>
      </section>
    )
  }

  const { workforceOutlook } = data
  const monthlyOutlook = workforceOutlook.monthlyOutlook
  const currentMonth = monthlyOutlook[0]

  return (
    <section className="analytics-page workforce-outlook-page">
      <div className="analytics-detail-back">
        <Link to="/analytics">
          ← Back to Executive Analytics
        </Link>
      </div>

      <div className="analytics-header">
        <div>
          <h2>Workforce Outlook</h2>
          <p>
            Average monthly committed capacity and open workforce demand across the upcoming months.
          </p>
        </div>
      </div>

      <div className="analytics-detail-kpi-grid">
        <div className="analytics-detail-card">
          <span>Outlook Horizon</span>
          <strong>
            {monthlyOutlook.length} months
          </strong>
        </div>

        <div className="analytics-detail-card">
          <span>Total Workforce Capacity</span>
          <strong>
            {workforceOutlook.totalCapacity.toFixed(1)}%
          </strong>
        </div>

        <div className="analytics-detail-card">
          <span>Current Month Average Committed</span>
          <strong>
            {currentMonth
              ? formatPercentage(
                  currentMonth.committedAllocation,
                )
              : '0.0%'}
          </strong>
        </div>

        <div className="analytics-detail-card">
          <span>Current Month Average Available</span>
          <strong>
            {currentMonth
              ? formatPercentage(
                  currentMonth.availableCapacity,
                )
              : '0.0%'}
          </strong>
        </div>

        <div className="analytics-detail-card">
          <span>Current Open Demand</span>
          <strong>
            {currentMonth?.openDemand ?? 0}
          </strong>
        </div>

        <div className="analytics-detail-card">
          <span>Open Requirements</span>
          <strong>
            {currentMonth?.openRequirements ?? 0}
          </strong>
        </div>
      </div>

      <div className="analytics-section workforce-outlook-summary">
        <div className="analytics-section-header">
          <h3>Monthly Workforce Outlook</h3>
          <p>
            Average daily committed capacity across each calendar month, remaining workforce capacity, and open staffing demand.
          </p>
        </div>

        {monthlyOutlook.length === 0 ? (
          <div className="analytics-panel">
            <div className="analytics-empty-chart">
              No workforce outlook data is available.
            </div>
          </div>
        ) : (
          <div className="analytics-panel">
            <div className="workforce-outlook-table-wrapper">
              <table className="workforce-outlook-table">
                <thead>
                  <tr>
                    <th>Month</th>
                    <th>Average Committed Capacity</th>
                    <th>Available Capacity</th>
                    <th>Open Demand</th>
                    <th>Open Requirements</th>
                  </tr>
                </thead>

                <tbody>
                  {monthlyOutlook.map((month) => (
                    <tr key={month.month}>
                      <td>
                        <span className="outlook-month">
                          {month.monthLabel}
                        </span>
                      </td>

                      <td className="outlook-capacity-cell">
                        <div className="outlook-capacity-value">
                          <strong>
                            {formatPercentage(
                              month.committedAllocation,
                            )}
                          </strong>
                        </div>

                        <div className="outlook-capacity-track">
                          <div
                            className="outlook-capacity-fill committed"
                            style={{
                              width: `${Math.min(
                                month.committedAllocation,
                                100,
                              )}%`,
                            }}
                          />
                        </div>
                      </td>

                      <td className="outlook-capacity-cell">
                        <div className="outlook-capacity-value">
                          <strong>
                            {formatPercentage(
                              month.availableCapacity,
                            )}
                          </strong>
                        </div>

                        <div className="outlook-capacity-track">
                          <div
                            className="outlook-capacity-fill available"
                            style={{
                              width: `${Math.min(
                                month.availableCapacity,
                                100,
                              )}%`,
                            }}
                          />
                        </div>
                      </td>

                      <td>
                        <span className="outlook-number">
                          {month.openDemand}
                        </span>

                        <span className="outlook-subtext">
                          resource demand
                        </span>
                      </td>

                      <td>
                        <span className="outlook-number">
                          {month.openRequirements}
                        </span>

                        <span className="outlook-subtext">
                          open requirement
                          {month.openRequirements === 1
                            ? ''
                            : 's'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      <div className="analytics-panel workforce-outlook-guide">
        <div className="analytics-panel-header workforce-outlook-guide-intro">
          <div>
            <h3>How to interpret this view</h3>
            <p>
              Use this page to understand how much workforce capacity is
              currently committed, how much remains available, and how
              much open staffing demand exists across the displayed
              months.
            </p>
          </div>
        </div>

        <div className="workforce-outlook-guide-grid">
          <div className="workforce-outlook-guide-item">
            <strong>Committed Capacity</strong>
            <p>
              The average percentage of total workforce capacity assigned through active allocations across all calendar days in the month. Sequential allocations are measured on their respective days, not added together.
            </p>
          </div>

          <div className="workforce-outlook-guide-item">
            <strong>Available Capacity</strong>
            <p>
The remaining percentage after subtracting average committed capacity from total workforce capacity. If committed capacity exceeds 100%, available capacity is shown as 0%.
            </p>
          </div>

          <div className="workforce-outlook-guide-item">
            <strong>Open Demand</strong>
            <p>
              The total number of workforce positions requested by
              staffing requirements that are currently open for that
              month.
            </p>
          </div>

          <div className="workforce-outlook-guide-item">
            <strong>Open Requirements</strong>
            <p>
              The number of open staffing requirements contributing to
              the demand shown for that month.
            </p>
          </div>
        </div>

        <div className="workforce-outlook-basis">
          <strong>Planning basis:</strong>{' '}
          Committed capacity is calculated as the average of daily active allocation totals across each calendar month, normalized against the current employee count. Total workforce capacity is represented as 100%. This is a planning view based on recorded allocations and known staffing requirements, not a predictive forecast.
        </div>
      </div>
    </section>
  )
}

export default WorkforceOutlookPage