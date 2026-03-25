const DATA_FILES = {
  customers: "data/customers.json",
  travel_plans: "data/travel_plans.json",
  hotel_bookings: "data/hotel_bookings.json",
  transport_bookings: "data/transport_bookings.json",
  payments: "data/payments.json",
  guides: "data/guides.json",
  feedback: "data/feedback.json",
  tour_activities: "data/tour_activities.json",
};

function toNumber(value) {
  const n = Number(value);
  return Number.isFinite(n) ? n : 0;
}

function fmtCurrency(value) {
  return `$${toNumber(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function monthKey(dateValue) {
  if (!dateValue) return null;
  const d = new Date(dateValue);
  if (Number.isNaN(d.getTime())) return null;
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  return `${y}-${m}`;
}

async function loadData() {
  const entries = await Promise.all(
    Object.entries(DATA_FILES).map(async ([key, path]) => {
      const res = await fetch(path);
      if (!res.ok) return [key, []];
      return [key, await res.json()];
    })
  );
  return Object.fromEntries(entries);
}

function buildBase(data) {
  const tpById = new Map(data.travel_plans.map((r) => [r.travel_plan_id, r]));

  const payById = new Map();
  for (const p of data.payments) {
    if (!payById.has(p.travel_plan_id)) payById.set(p.travel_plan_id, []);
    payById.get(p.travel_plan_id).push(p);
  }

  const fbById = new Map();
  for (const f of data.feedback) {
    if (!fbById.has(f.travel_plan_id)) fbById.set(f.travel_plan_id, []);
    fbById.get(f.travel_plan_id).push(f);
  }

  const hbById = new Map();
  for (const h of data.hotel_bookings) {
    if (!hbById.has(h.travel_plan_id)) hbById.set(h.travel_plan_id, []);
    hbById.get(h.travel_plan_id).push(h);
  }

  const tbById = new Map();
  for (const t of data.transport_bookings) {
    if (!tbById.has(t.travel_plan_id)) tbById.set(t.travel_plan_id, []);
    tbById.get(t.travel_plan_id).push(t);
  }

  return { tpById, payById, fbById, hbById, tbById };
}

function computeKpis(data, idx) {
  const totalBookings = new Set(data.travel_plans.map((r) => r.travel_plan_id)).size;
  const totalRevenue = data.payments.reduce((s, p) => s + toNumber(p.amount), 0);
  const ratings = data.feedback.map((f) => toNumber(f.rating)).filter((n) => n > 0);
  const avgRating = ratings.length ? ratings.reduce((a, b) => a + b, 0) / ratings.length : 0;
  const uniqueCustomers = new Set(data.travel_plans.map((r) => r.customer_id)).size;

  let completedTrips = 0;
  for (const r of data.travel_plans) {
    if (String(r.status || "").toLowerCase() === "completed") completedTrips += 1;
  }

  const feedbackCoverage = totalBookings
    ? (new Set(data.feedback.map((f) => f.travel_plan_id)).size / totalBookings) * 100
    : 0;

  const completionRate = totalBookings ? (completedTrips / totalBookings) * 100 : 0;
  const revenuePerBooking = totalBookings ? totalRevenue / totalBookings : 0;

  return {
    totalBookings,
    totalRevenue,
    avgRating,
    uniqueCustomers,
    completionRate,
    revenuePerBooking,
    completedTrips,
    feedbackCoverage,
  };
}

function groupBy(arr, keyFn, valFn = () => 1, reducer = (a, b) => a + b, init = 0) {
  const m = new Map();
  for (const item of arr) {
    const k = keyFn(item);
    const v = valFn(item);
    m.set(k, m.has(k) ? reducer(m.get(k), v) : reducer(init, v));
  }
  return m;
}

function getRevenueByDestination(data, idx) {
  const map = new Map();
  for (const p of data.payments) {
    const tp = idx.tpById.get(p.travel_plan_id);
    if (!tp) continue;
    const d = tp.destination || "Unknown";
    map.set(d, (map.get(d) || 0) + toNumber(p.amount));
  }
  return [...map.entries()]
    .map(([destination, revenue]) => ({ destination, revenue }))
    .sort((a, b) => b.revenue - a.revenue);
}

function getBookingsByDestination(data) {
  const grouped = groupBy(data.travel_plans, (r) => r.destination || "Unknown", () => 1);
  return [...grouped.entries()]
    .map(([destination, bookings]) => ({ destination, bookings }))
    .sort((a, b) => b.bookings - a.bookings);
}

function getMonthlyBookings(data) {
  const uniq = new Map();
  for (const r of data.travel_plans) {
    const m = monthKey(r.start_date);
    if (!m) continue;
    if (!uniq.has(m)) uniq.set(m, new Set());
    uniq.get(m).add(r.travel_plan_id);
  }
  return [...uniq.entries()]
    .map(([month, ids]) => ({ month, bookings: ids.size }))
    .sort((a, b) => a.month.localeCompare(b.month));
}

function getTransportMix(data) {
  const grouped = groupBy(data.transport_bookings, (r) => r.transport_type || "Unknown", () => 1);
  return [...grouped.entries()]
    .map(([transport_type, count]) => ({ transport_type, count }))
    .sort((a, b) => b.count - a.count);
}

function getRevenueByPaymentMethod(data) {
  const grouped = groupBy(data.payments, (r) => r.payment_method || "Unknown", (r) => toNumber(r.amount));
  return [...grouped.entries()]
    .map(([payment_method, revenue]) => ({ payment_method, revenue }))
    .sort((a, b) => b.revenue - a.revenue);
}

function getMonthlyRevenue(data) {
  const grouped = groupBy(
    data.payments,
    (r) => monthKey(r.payment_date),
    (r) => toNumber(r.amount)
  );
  return [...grouped.entries()]
    .filter(([month]) => !!month)
    .map(([month, revenue]) => ({ month, revenue }))
    .sort((a, b) => a.month.localeCompare(b.month));
}

function getPerformance(data, idx) {
  const rows = [];
  for (const tp of data.travel_plans) {
    const hotels = idx.hbById.get(tp.travel_plan_id) || [{ hotel_name: "Unknown" }];
    const fbs = idx.fbById.get(tp.travel_plan_id) || [];
    const pays = idx.payById.get(tp.travel_plan_id) || [];

    const planRating = fbs.length ? fbs.reduce((s, r) => s + toNumber(r.rating), 0) / fbs.length : null;
    const planPayment = pays.length ? pays.reduce((s, p) => s + toNumber(p.amount), 0) / pays.length : null;

    for (const h of hotels) {
      rows.push({
        travel_plan_id: tp.travel_plan_id,
        destination: tp.destination || "Unknown",
        hotel_name: h.hotel_name || "Unknown",
        planRating,
        feedbackCount: fbs.length,
        planPayment,
      });
    }
  }

  const grouped = new Map();
  for (const r of rows) {
    const key = `${r.destination}__${r.hotel_name}`;
    if (!grouped.has(key)) {
      grouped.set(key, {
        destination: r.destination,
        hotel_name: r.hotel_name,
        ratingSum: 0,
        ratingCnt: 0,
        feedback_count: 0,
        paymentSum: 0,
        paymentCnt: 0,
        tripIds: new Set(),
      });
    }
    const g = grouped.get(key);
    if (r.planRating !== null) {
      g.ratingSum += r.planRating;
      g.ratingCnt += 1;
    }
    g.feedback_count += r.feedbackCount;
    if (r.planPayment !== null) {
      g.paymentSum += r.planPayment;
      g.paymentCnt += 1;
    }
    g.tripIds.add(r.travel_plan_id);
  }

  const out = [...grouped.values()].map((g) => ({
    destination: g.destination,
    hotel_name: g.hotel_name,
    avg_rating: g.ratingCnt ? Number((g.ratingSum / g.ratingCnt).toFixed(2)) : null,
    feedback_count: g.feedback_count,
    avg_payment: g.paymentCnt ? Number((g.paymentSum / g.paymentCnt).toFixed(2)) : null,
    trips: g.tripIds.size,
  }));

  out.sort((a, b) => (b.avg_rating || 0) - (a.avg_rating || 0) || (b.avg_payment || 0) - (a.avg_payment || 0));
  return out;
}

function getStatusByDestination(data) {
  const grouped = groupBy(
    data.travel_plans,
    (r) => `${r.destination || "Unknown"}__${r.status || "Unknown"}`,
    () => 1
  );
  return [...grouped.entries()].map(([key, count]) => {
    const [destination, status] = key.split("__");
    return { destination, status, count };
  });
}

function getRatingTrend(data) {
  const tmp = [];
  const tpMap = new Map(data.travel_plans.map((r) => [r.travel_plan_id, r]));
  for (const f of data.feedback) {
    const tp = tpMap.get(f.travel_plan_id);
    if (!tp) continue;
    const month = monthKey(tp.start_date);
    if (!month) continue;
    tmp.push({ month, rating: toNumber(f.rating) });
  }

  const grouped = new Map();
  for (const row of tmp) {
    if (!grouped.has(row.month)) grouped.set(row.month, []);
    grouped.get(row.month).push(row.rating);
  }

  return [...grouped.entries()]
    .map(([month, arr]) => ({
      month,
      avg_rating: Number((arr.reduce((a, b) => a + b, 0) / arr.length).toFixed(2)),
    }))
    .sort((a, b) => a.month.localeCompare(b.month));
}

function getTopCustomers(data) {
  const customerMap = new Map(data.customers.map((c) => [c.customer_id, c]));
  const tpCustomer = new Map(data.travel_plans.map((t) => [t.travel_plan_id, t.customer_id]));

  const grouped = new Map();
  for (const p of data.payments) {
    const customerId = tpCustomer.get(p.travel_plan_id);
    if (!customerId) continue;
    if (!grouped.has(customerId)) grouped.set(customerId, { total_spend: 0, trip_ids: new Set() });
    const g = grouped.get(customerId);
    g.total_spend += toNumber(p.amount);
    g.trip_ids.add(p.travel_plan_id);
  }

  return [...grouped.entries()]
    .map(([customer_id, g]) => {
      const c = customerMap.get(customer_id) || {};
      return {
        customer_id,
        customer_name: `${c.first_name || ""} ${c.last_name || ""}`.trim() || String(customer_id),
        total_spend: Number(g.total_spend.toFixed(2)),
        trips: g.trip_ids.size,
      };
    })
    .sort((a, b) => b.total_spend - a.total_spend);
}

function getLowRatedHotels(perf) {
  return perf
    .filter((r) => r.feedback_count > 0)
    .sort((a, b) => (a.avg_rating || 0) - (b.avg_rating || 0) || b.feedback_count - a.feedback_count)
    .slice(0, 10);
}

function getActivitySpendByDestination(data) {
  const tpMap = new Map(data.travel_plans.map((r) => [r.travel_plan_id, r.destination || "Unknown"]));
  const grouped = new Map();

  for (const a of data.tour_activities) {
    const destination = tpMap.get(a.travel_plan_id);
    if (!destination) continue;
    const cost = toNumber(a.cost ?? a.entry_fee ?? 0);
    grouped.set(destination, (grouped.get(destination) || 0) + cost);
  }

  return [...grouped.entries()]
    .map(([destination, activity_spend]) => ({ destination, activity_spend }))
    .sort((a, b) => b.activity_spend - a.activity_spend);
}

function renderKpis(kpis) {
  const items = [
    ["Total Bookings", String(kpis.totalBookings)],
    ["Total Revenue", fmtCurrency(kpis.totalRevenue)],
    ["Average Rating", kpis.avgRating.toFixed(2)],
    ["Unique Customers", String(kpis.uniqueCustomers)],
    ["Completion Rate", `${kpis.completionRate.toFixed(2)}%`],
    ["Revenue / Booking", fmtCurrency(kpis.revenuePerBooking)],
    ["Completed Trips", String(kpis.completedTrips)],
    ["Feedback Coverage", `${kpis.feedbackCoverage.toFixed(2)}%`],
  ];

  const grid = document.getElementById("kpiGrid");
  grid.innerHTML = items
    .map(
      ([label, value]) =>
        `<article class="kpi"><div class="label">${label}</div><div class="value">${value}</div></article>`
    )
    .join("");
}

function renderTable(tableId, rows, cols) {
  const tbody = document.querySelector(`#${tableId} tbody`);
  tbody.innerHTML = rows
    .map((r) => `<tr>${cols.map((c) => `<td>${r[c] ?? "-"}</td>`).join("")}</tr>`)
    .join("");
}

function renderInsights(revenueDestination, topCustomers, lowHotels) {
  const insights = [];
  if (revenueDestination.length) {
    const top = revenueDestination[0];
    insights.push(`Top revenue destination is ${top.destination} (${fmtCurrency(top.revenue)}).`);
  }
  if (topCustomers.length) {
    const top = topCustomers[0];
    insights.push(`Highest-spend customer is ${top.customer_name} (${fmtCurrency(top.total_spend)}).`);
  }
  if (lowHotels.length) {
    const low = lowHotels[0];
    insights.push(`Lowest-rated hotel is ${low.hotel_name} in ${low.destination} (rating ${toNumber(low.avg_rating).toFixed(2)}).`);
  }
  document.getElementById("keyInsights").innerHTML = insights.map((s) => `<li>${s}</li>`).join("");
}

function initTabs() {
  const tabs = document.querySelectorAll(".tab");
  const panels = document.querySelectorAll(".tab-panel");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      panels.forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      document.getElementById(tab.dataset.tab).classList.add("active");
    });
  });
}

function chartLayout(title) {
  return {
    title,
    paper_bgcolor: "#111827",
    plot_bgcolor: "#111827",
    font: { color: "#e5e7eb", family: "Manrope, sans-serif" },
    xaxis: { gridcolor: "rgba(148,163,184,0.2)", zerolinecolor: "rgba(148,163,184,0.2)" },
    yaxis: { gridcolor: "rgba(148,163,184,0.2)", zerolinecolor: "rgba(148,163,184,0.2)" },
    margin: { t: 48, l: 48, r: 24, b: 48 },
  };
}

function renderChartFallback(divId, message) {
  const el = document.getElementById(divId);
  if (!el) return;
  el.innerHTML = `<div style="color:#94a3b8;padding:20px;">${message}</div>`;
}

function safeNewPlot(divId, data, layout, config, emptyMessage = "No data available") {
  try {
    if (!Array.isArray(data) || data.length === 0) {
      renderChartFallback(divId, emptyMessage);
      return;
    }
    Plotly.newPlot(divId, data, layout, config);
  } catch (err) {
    console.error(`Chart render failed: ${divId}`, err);
    renderChartFallback(divId, "Chart could not be rendered for current data.");
  }
}

function renderCharts(payload) {
  const {
    bookingsDestination,
    monthlyBookings,
    transportMix,
    revenuePayment,
    monthlyRevenue,
    revenueDestination,
    topCustomers,
    performance,
    lowHotels,
    ratingTrend,
    statusDestination,
    activitySpend,
  } = payload;

  const rootLabel = "All Destinations";
  const treemapLabels = [rootLabel, ...revenueDestination.map((d) => d.destination)];
  const treemapParents = ["", ...revenueDestination.map(() => rootLabel)];
  const treemapValues = [
    revenueDestination.reduce((s, d) => s + toNumber(d.revenue), 0),
    ...revenueDestination.map((d) => d.revenue),
  ];

  safeNewPlot("revenueTreemap", revenueDestination.length ? [{
    type: "treemap",
    labels: treemapLabels,
    parents: treemapParents,
    values: treemapValues,
    marker: { colors: treemapValues, colorscale: "Blues" },
  }] : [], chartLayout("Revenue Share by Destination"), { responsive: true });

  safeNewPlot("topCustomersChart", topCustomers.length ? [{
    type: "bar",
    x: topCustomers.slice(0, 8).map((d) => d.customer_name),
    y: topCustomers.slice(0, 8).map((d) => d.total_spend),
    marker: { color: topCustomers.slice(0, 8).map((d) => d.total_spend), colorscale: "Tealgrn" },
  }] : [], chartLayout("Top Customers by Spend"), { responsive: true });

  safeNewPlot("bookingsDestinationChart", bookingsDestination.length ? [{
    type: "bar",
    x: bookingsDestination.map((d) => d.destination),
    y: bookingsDestination.map((d) => d.bookings),
    marker: { color: bookingsDestination.map((d) => d.bookings), colorscale: "Sunset" },
  }] : [], chartLayout("Q11: Bookings per Destination"), { responsive: true });

  safeNewPlot("monthlyBookingChart", monthlyBookings.length ? [{
    type: "scatter",
    mode: "lines+markers",
    x: monthlyBookings.map((d) => d.month),
    y: monthlyBookings.map((d) => d.bookings),
    line: { color: "#60a5fa", width: 3 },
  }] : [], chartLayout("Q11: Monthly Booking Trend"), { responsive: true });

  safeNewPlot("transportMixChart", transportMix.length ? [{
    type: "pie",
    labels: transportMix.map((d) => d.transport_type),
    values: transportMix.map((d) => d.count),
    hole: 0.45,
  }] : [], { ...chartLayout("Q11: Transport Type Mix"), xaxis: undefined, yaxis: undefined }, { responsive: true });

  safeNewPlot("revenuePaymentMethodChart", revenuePayment.length ? [{
    type: "bar",
    x: revenuePayment.map((d) => d.payment_method),
    y: revenuePayment.map((d) => d.revenue),
    marker: { color: "#34d399" },
  }] : [], chartLayout("Q11: Revenue by Payment Method"), { responsive: true });

  safeNewPlot("monthlyRevenueChart", monthlyRevenue.length ? [{
    type: "scatter",
    mode: "lines",
    fill: "tozeroy",
    x: monthlyRevenue.map((d) => d.month),
    y: monthlyRevenue.map((d) => d.revenue),
    line: { color: "#f59e0b", width: 2 },
  }] : [], chartLayout("Q11: Monthly Revenue Trend"), { responsive: true });

  safeNewPlot("spendRatingScatter", performance.length ? [{
    type: "scatter",
    mode: "markers",
    x: performance.map((d) => d.avg_payment || 0),
    y: performance.map((d) => d.avg_rating || 0),
    text: performance.map((d) => `${d.destination} - ${d.hotel_name}`),
    marker: {
      size: performance.map((d) => Math.max(8, (d.trips || 1) * 4)),
      color: performance.map((d) => d.trips || 0),
      colorscale: "Viridis",
      opacity: 0.8,
    },
  }] : [], chartLayout("Q12: Avg Spend vs Avg Rating by Destination/Hotel"), { responsive: true });

  safeNewPlot("lowRatedHotelsChart", lowHotels.length ? [{
    type: "bar",
    x: lowHotels.map((d) => d.hotel_name),
    y: lowHotels.map((d) => d.avg_rating || 0),
    marker: { color: "#ef4444" },
  }] : [], chartLayout("Q12: Lowest Rated Hotels (Needs Attention)"), { responsive: true });

  safeNewPlot("monthlyRatingChart", ratingTrend.length ? [{
    type: "scatter",
    mode: "lines+markers",
    x: ratingTrend.map((d) => d.month),
    y: ratingTrend.map((d) => d.avg_rating),
    line: { color: "#a78bfa", width: 3 },
  }] : [], chartLayout("Q12: Monthly Average Feedback Rating"), { responsive: true });

  const statusTraces = statusDestination.length ? statusDestination.reduce((acc, row) => {
    let s = acc.find((x) => x.name === row.status);
    if (!s) {
      s = { type: "bar", name: row.status, x: [], y: [] };
      acc.push(s);
    }
    s.x.push(row.destination);
    s.y.push(row.count);
    return acc;
  }, []) : [];
  safeNewPlot("statusByDestinationChart", statusTraces, { ...chartLayout("Q12: Planned vs Completed Trips by Destination"), barmode: "group" }, { responsive: true });

  safeNewPlot("activitySpendChart", activitySpend.length ? [{
    type: "funnel",
    y: activitySpend.map((d) => d.destination),
    x: activitySpend.map((d) => d.activity_spend),
    marker: { color: "#f97316" },
  }] : [], chartLayout("Activity/Attraction Spend by Destination"), { responsive: true });
}

async function main() {
  initTabs();
  const data = await loadData();
  const idx = buildBase(data);

  const kpis = computeKpis(data, idx);
  const bookingsDestination = getBookingsByDestination(data);
  const monthlyBookings = getMonthlyBookings(data);
  const transportMix = getTransportMix(data);
  const revenuePayment = getRevenueByPaymentMethod(data);
  const monthlyRevenue = getMonthlyRevenue(data);
  const revenueDestination = getRevenueByDestination(data, idx);
  const topCustomers = getTopCustomers(data);
  const performance = getPerformance(data, idx);
  const lowHotels = getLowRatedHotels(performance);
  const ratingTrend = getRatingTrend(data);
  const statusDestination = getStatusByDestination(data);
  const activitySpend = getActivitySpendByDestination(data);

  renderKpis(kpis);
  renderInsights(revenueDestination, topCustomers, lowHotels);

  renderTable("performanceTable", performance, [
    "destination",
    "hotel_name",
    "avg_rating",
    "feedback_count",
    "avg_payment",
    "trips",
  ]);

  renderTable("topCustomersTable", topCustomers.slice(0, 8), [
    "customer_id",
    "customer_name",
    "total_spend",
    "trips",
  ]);

  renderCharts({
    bookingsDestination,
    monthlyBookings,
    transportMix,
    revenuePayment,
    monthlyRevenue,
    revenueDestination,
    topCustomers,
    performance,
    lowHotels,
    ratingTrend,
    statusDestination,
    activitySpend,
  });
}

main().catch((err) => {
  console.error(err);
  document.body.innerHTML = `<pre style="color:#fca5a5;padding:16px;">Failed to load dashboard data.\n${String(err)}</pre>`;
});
