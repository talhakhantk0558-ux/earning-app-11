#include <iostream>
#include <vector>
#include <cmath>
#include <algorithm>
#include <iomanip>

struct Candle {
    double open;
    double high;
    double low;
    double close;
};

struct SignalOutput {
    std::string signal;
    int score;
    double price;
    double rsi;
};

std::vector<double> calcEMA(const std::vector<double>& vals, int period) {
    if (vals.empty()) return {};
    double k = 2.0 / (period + 1.0);
    std::vector<double> out;
    out.reserve(vals.size());
    out.push_back(vals[0]);
    for (size_t i = 1; i < vals.size(); ++i) {
        out.push_back(vals[i] * k + out.back() * (1.0 - k));
    }
    return out;
}

double calcRSI(const std::vector<double>& closes, int period = 14) {
    if (static_cast<int>(closes.size()) <= period) return 50.0;
    double gains = 0.0, losses = 0.0;
    size_t start = closes.size() - static_cast<size_t>(period);
    for (size_t i = start; i < closes.size(); ++i) {
        double diff = closes[i] - closes[i - 1];
        if (diff >= 0.0) gains += diff;
        else losses += std::abs(diff);
    }
    double avgG = gains / period;
    double avgL = losses / period;
    if (avgL == 0.0) return 100.0;
    double rs = avgG / avgL;
    return 100.0 - (100.0 / (1.0 + rs));
}

double calcATR(const std::vector<Candle>& candles, int period = 14) {
    if (candles.size() < 2) return 0.0004;
    size_t start = candles.size() > static_cast<size_t>(period) ? candles.size() - static_cast<size_t>(period) : 1;
    double sum = 0.0;
    int count = 0;
    for (size_t i = start; i < candles.size(); ++i) {
        double tr = std::max({
            candles[i].high - candles[i].low,
            std::abs(candles[i].high - candles[i - 1].close),
            std::abs(candles[i].low - candles[i - 1].close)
        });
        sum += tr;
        count++;
    }
    return count > 0 ? (sum / count) : 0.0004;
}

SignalOutput evaluateSignal(const std::vector<Candle>& candles, int threshold = 80) {
    std::vector<double> closes;
    closes.reserve(candles.size());
    for (const auto& c : candles) closes.push_back(c.close);

    double last = closes.back();
    double e8 = calcEMA(closes, 8).back();
    double e21 = calcEMA(closes, 21).back();
    double e50 = calcEMA(closes, 50).back();
    double rsi = calcRSI(closes, 14);
    double atr = calcATR(candles, 14);

    std::vector<double> e12 = calcEMA(closes, 12);
    std::vector<double> e26 = calcEMA(closes, 26);
    std::vector<double> macdLine(closes.size());
    for (size_t i = 0; i < closes.size(); ++i) macdLine[i] = e12[i] - e26[i];
    std::vector<double> sigLine = calcEMA(macdLine, 9);
    double hist = macdLine.back() - sigLine.back();
    double prevHist = macdLine.size() > 1 ? (macdLine[macdLine.size() - 2] - sigLine[sigLine.size() - 2]) : 0.0;

    size_t winStart = closes.size() >= 20 ? closes.size() - 20 : 0;
    double mean = 0.0;
    for (size_t i = winStart; i < closes.size(); ++i) mean += closes[i];
    mean /= static_cast<double>(closes.size() - winStart);

    double var = 0.0;
    for (size_t i = winStart; i < closes.size(); ++i) {
        double d = closes[i] - mean;
        var += d * d;
    }
    double sd = std::sqrt(var / static_cast<double>(closes.size() - winStart));
    double bbUpper = mean + 2.0 * sd;
    double bbLower = mean - 2.0 * sd;

    int callPts = 0, putPts = 0;
    if (e8 > e21 && e21 >= e50) callPts += 25;
    else if (e8 < e21 && e21 <= e50) putPts += 25;

    if (rsi >= 55.0 && rsi <= 74.0) callPts += 25;
    else if (rsi <= 45.0 && rsi >= 26.0) putPts += 25;

    if (hist > 0.0 && hist > prevHist) callPts += 20;
    else if (hist < 0.0 && hist < prevHist) putPts += 20;

    if (last >= mean && last < bbUpper) callPts += 15;
    else if (last <= mean && last > bbLower) putPts += 15;

    const Candle& lastC = candles.back();
    double body = std::abs(lastC.close - lastC.open);
    if (body >= atr * 0.45) {
        if (lastC.close > lastC.open) callPts += 15;
        else if (lastC.close < lastC.open) putPts += 15;
    }

    int score = std::max(callPts, putPts);
    std::string sig = "FILTERED / WAIT";
    if (callPts >= threshold && callPts > putPts) sig = "STRONG CALL (UP)";
    else if (putPts >= threshold && putPts > callPts) sig = "STRONG PUT (DOWN)";

    return {sig, score, last, rsi};
}

int main() {
    std::vector<Candle> data;
    double p = 1.08450;
    for (int i = 0; i < 65; ++i) {
        double o = p;
        double c = std::max(0.0001, o + std::sin(i * 0.25) * 0.0005 + (((i % 7) - 3) * 0.00015));
        double h = std::max(o, c) + 0.0002;
        double l = std::min(o, c) - 0.0002;
        data.push_back({o, h, l, c});
        p = c;
    }

    SignalOutput res = evaluateSignal(data, 80);
    std::cout << std::fixed << std::setprecision(5);
    std::cout << "Signal : " << res.signal << "\n";
    std::cout << "Score  : " << res.score << "%\n";
    std::cout << "Price  : " << res.price << "\n";
    std::cout << "RSI    : " << std::setprecision(2) << res.rsi << "\n";
    return 0;
}
