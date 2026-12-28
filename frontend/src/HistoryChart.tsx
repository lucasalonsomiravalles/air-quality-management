import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { HistoryRecord } from './dashboardTypes'
import { formatMonth, formatNumber } from './format'

type Props = { data: HistoryRecord[] }

function HistoryChart({ data }: Props) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data} margin={{ top: 12, right: 12, left: -18, bottom: 0 }}>
        <defs>
          <linearGradient id="pm10Gradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.32} />
            <stop offset="92%" stopColor="#3b82f6" stopOpacity={0.015} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#25332f" strokeDasharray="3 5" vertical={false} />
        <XAxis
          dataKey="date"
          tickFormatter={(value: string) =>
            new Date(`${value.slice(0, 10)}T00:00:00`).getFullYear().toString()
          }
          tick={{ fill: '#75867f', fontSize: 11 }}
          tickLine={false}
          axisLine={false}
          minTickGap={42}
        />
        <YAxis
          tick={{ fill: '#75867f', fontSize: 11 }}
          tickLine={false}
          axisLine={false}
          width={45}
        />
        <Tooltip
          contentStyle={{
            background: '#17211e',
            border: '1px solid #33433d',
            borderRadius: 10,
            color: '#eaf1ed',
          }}
          labelFormatter={(value) => formatMonth(String(value))}
          formatter={(value) => [`${formatNumber(Number(value))} µg/m³`, 'PM10']}
        />
        <Area
          type="monotone"
          dataKey="pm10"
          stroke="#60a5fa"
          strokeWidth={2}
          fill="url(#pm10Gradient)"
          connectNulls={false}
          dot={false}
          activeDot={{ r: 4, fill: '#93c5fd', stroke: '#17211e', strokeWidth: 2 }}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}

export default HistoryChart
