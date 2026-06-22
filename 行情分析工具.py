#!/usr/bin/env python3
"""
润哥的投资 - 东方财富行情分析工具
使用东方财富公开API获取A股/港股实时行情
"""
import subprocess, json, sys

CURL = None  # 不再使用列表

def api_get(url, retries=2):
    """通过curl获取API数据"""
    for i in range(retries + 1):
        try:
            cmd = 'curl -s --noproxy "*" -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" "' + url + '"'
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=15)
            if result.stdout and len(result.stdout) > 10:
                return json.loads(result.stdout)
        except:
            pass
    return None

def stock_secid(code):
    code = code.strip().upper()
    if code.endswith(".HK"):
        return code.replace(".HK", ""), 0  # 港股
    if code.startswith(("6", "9")):
        return code, 1  # 沪市
    if code.startswith(("0", "3")):
        return code, 0  # 深市
    return code, 0

# ============ 1. 大盘指数 ============
def indices():
    ids = ["1.000001", "0.399001", "0.399006", "1.000688", "0.399300"]
    names = {"1.000001": "上证指数", "0.399001": "深证成指", "0.399006": "创业板指",
             "1.000688": "科创50", "0.399300": "沪深300"}

    datas = []
    for sid in ids:
        url = f"https://push2.eastmoney.com/api/qt/stock/get?secid={sid}&fields=f43,f44,f45,f46,f60,f169,f170,f171&fltt=2&invt=2"
        d = api_get(url)
        if d and d.get("data"):
            datas.append(d["data"])

    if not datas: return print("⚠️ 无法获取指数数据")

    print(f"\n{'='*55}")
    print(f" 【大盘指数】")
    print(f"{'='*55}")
    print(f"{'指数名':<10} {'最新价':<10} {'涨跌幅':<10} {'涨跌点':<8} {'成交额':<10}")
    print("-"*55)
    for d in datas:
        name = names.get(f"{d.get('f57','')}.{d.get('f58','')}", d.get('f58','指数'))
        # 通过code匹配
        sid = f"1.{d.get('f57','')}" if d.get('f57','').startswith(('6','9')) else f"0.{d.get('f57','')}"
        name = names.get(sid, d.get('f58','指数'))
        color = "\033[1;31m" if d.get("f170",0) < 0 else "\033[1;32m"
        print(f" {name:<8} {d.get('f43',0):<10.2f} {color}{d.get('f170',0):>+7.2f}%{chr(27)+'[0m'} {d.get('f169',0):>+7.2f} {fmt_amt(d.get('f171',0)):<10}")
    print(f"{'='*55}\n")

# ============ 2. 个股实时行情 ============
def realtime_quote(code):
    scode, market = stock_secid(code)
    url = f"https://push2.eastmoney.com/api/qt/stock/get?secid={market}.{scode}&fields=f43,f44,f45,f46,f47,f48,f57,f58,f60,f169,f170,f168,f162,f116,f117,f15&fltt=2&invt=2"
    d = api_get(url)
    if not d or not d.get("data"):
        return print(f"⚠️ 未获取到 {code} 的数据")

    d = d["data"]
    c = "\033[1;31m" if d.get("f170",0) < 0 else "\033[1;32m"
    print(f"\n{'='*55}")
    print(f" {d.get('f58','未知')} ({d.get('f57',code)})")
    print(f"{'='*55}")
    print(f" 最新价: {d.get('f43',0):.2f}  涨跌幅: {c}{d.get('f170',0):+.2f}%{chr(27)+'[0m'}  涨跌: {c}{d.get('f169',0):+.2f}{chr(27)+'[0m'}")
    print(f" 最高: {d.get('f44',0):.2f}  最低: {d.get('f45',0):.2f}  今开: {d.get('f46',0):.2f}")
    print(f" 昨收: {d.get('f60',0):.2f}  振幅: {d.get('f15',0):.2f}%")
    print(f" 成交量: {fmt_vol(d.get('f47',0))}  成交额: {fmt_amt(d.get('f48',0))}  换手率: {d.get('f168',0):.2f}%")
    print(f" 市盈率(动): {d.get('f162','N/A')}")
    print(f" 总市值: {fmt_mv(d.get('f116',0))}  流通市值: {fmt_mv(d.get('f117',0))}")
    if d.get("f50",0): print(f" 52周高: {d['f50']:.2f}  52周低: {d.get('f51',0):.2f}")
    print(f"{'='*55}\n")

# ============ 3. 批量行情 ============
def batch_quotes(codes):
    results = []
    for code in codes:
        scode, market = stock_secid(code)
        url = f"https://push2.eastmoney.com/api/qt/stock/get?secid={market}.{scode}&fields=f43,f44,f45,f46,f57,f58,f60,f169,f170,f162,f116&fltt=2&invt=2"
        d = api_get(url)
        if d and d.get("data"):
            results.append(d["data"])
    return results

def print_batch(codes, title="自选股"):
    items = batch_quotes(codes)
    print(f"\n{'='*55}")
    print(f" {title}")
    print(f"{'='*55}")
    print(f"{'代码':<8} {'名称':<10} {'最新价':<10} {'涨跌幅':<10} {'PE':<8}")
    print("-"*55)
    for d in items:
        c = "\033[1;31m" if d.get("f170",0) < 0 else "\033[1;32m"
        print(f" {d.get('f57',''):<6} {d.get('f58',''):<8} {d.get('f43',0):<10.2f} {c}{d.get('f170',0):>+7.2f}%{chr(27)+'[0m'} {d.get('f162','N/A')}")
    print(f"{'='*55}\n")

# ============ 4. K线 ============
def kline(code, count=20):
    scode, market = stock_secid(code)
    url = f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={market}.{scode}&ut=fa5fd1943c7b386f172d6893dbfd32bb&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=1&end=20500101&lmt={count}"
    d = api_get(url)
    if not d or not d.get("data"):
        return print("⚠️ 无法获取K线数据")

    klines = d["data"].get("klines", [])
    parsed = []
    for line in klines:
        p = line.split(",")
        parsed.append({"date": p[0], "close": float(p[2]), "chg": float(p[8]), "high": float(p[3]), "low": float(p[4]), "vol": float(p[5])})

    if not parsed: return

    first_close = parsed[0]["close"]
    last_close = parsed[-1]["close"]
    total_chg = ((last_close - first_close) / first_close) * 100 if first_close else 0

    print(f"\n{'='*55}")
    print(f" {code} 日K线 最近{len(parsed)}个交易日  区间涨幅: {total_chg:+.2f}%")
    print(f"{'='*55}")
    print(f"{'日期':<12} {'收盘':<8} {'涨跌幅':<8} {'最高':<8} {'最低':<8}")
    print("-"*55)
    for r in parsed[-10:]:
        c = "\033[1;31m" if r["chg"] < 0 else "\033[1;32m"
        print(f" {r['date']:<10} {r['close']:<8.2f} {c}{r['chg']:>+7.2f}%{chr(27)+'[0m'} {r['high']:<8.2f} {r['low']:<8.2f}")
    print(f"{'='*55}\n")

# ============ 5. 板块排行 ============
def sector_rank(top=10):
    url = f"https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz={top}&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&fs=m:90+t:2&fields=f12,f14,f3,f62,f184"
    d = api_get(url)
    if not d or not d.get("data"):
        return print("⚠️ 无法获取板块数据")

    items = d["data"].get("diff", [])
    print(f"\n{'='*55}")
    print(f" 【行业板块涨跌排行Top{len(items)}】")
    print(f"{'='*55}")
    print(f"{'排名':<4} {'板块名':<10} {'涨跌幅':<8} {'主力净流入':<12}")
    print("-"*55)
    for i, item in enumerate(items, 1):
        c = "\033[1;31m" if item.get("f3",0) < 0 else "\033[1;32m"
        inflow = item.get("f62",0) / 10000
        inflow_c = "\033[1;31m" if inflow < 0 else "\033[1;32m"
        print(f" {i:<3} {item.get('f14',''):<8} {c}{item.get('f3',0):>+6.2f}%{chr(27)+'[0m'} {inflow_c}{inflow:>+10.0f}万{chr(27)+'[0m'}")
    print(f"{'='*55}\n")

# ============ 6. 资金流向 ============
def money_flow(code, days=5):
    scode, market = stock_secid(code)
    url = f"https://push2his.eastmoney.com/api/qt/stock/fflow/kline/get?secid={market}.{scode}&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57&klt=1&lmt={days}"
    d = api_get(url)
    if not d or not d.get("data"):
        return print("⚠️ 无法获取资金流向")

    klines = d["data"].get("klines", [])
    print(f"\n{'='*55}")
    print(f" {code} 主力资金流向")
    print(f"{'='*55}")
    print(f"{'日期':<12} {'主力净流入':<14} {'小单净流入':<14}")
    print("-"*55)
    for line in klines:
        p = line.split(",")
        date, main, small = p[0], float(p[1])/10000, float(p[2])/10000
        mc = "\033[1;31m" if main < 0 else "\033[1;32m"
        print(f" {date:<10} {mc}{main:>+10.0f}万{chr(27)+'[0m'} {small:>+10.0f}万")
    print(f"{'='*55}\n")

# ============ 工具 ============
def fmt_vol(v):
    return f"{v/10000:.2f}万手" if v > 10000 else f"{v:.0f}手"
def fmt_amt(v):
    if v > 100000000: return f"{v/100000000:.2f}亿"
    if v > 10000: return f"{v/10000:.2f}万"
    return f"{v:.0f}元"
def fmt_mv(v):
    return f"{v/100000000:.2f}亿" if v > 100000000 else f"{v/10000:.2f}万"

# ============ 快捷命令 ============
def analyze_stock(code):
    """个股全景分析"""
    realtime_quote(code)
    kline(code, 30)
    money_flow(code, 5)

# ============ 菜单 ============
def menu():
    print("\n" + "▊"*55)
    print(f"  润哥的投资 - 东方财富行情分析")
    print("▊"*55)
    print("  0️⃣  大盘指数")
    print("  1️⃣  个股实时行情")
    print("  2️⃣  个股K线（日线）")
    print("  3️⃣  个股资金流向")
    print("  4️⃣  行业板块排行")
    print("  5️⃣  自选股批量行情")
    print("  6️⃣  个股全景分析")
    print("  q️⃣  退出")
    print("▊"*55)

def main():
    watchlists = {
        "锂矿": ["000762", "002460", "002466", "002497"],
        "有色": ["601899", "601600", "600362"],
        "周期": ["600188", "00883.HK", "601225"],
    }

    while True:
        menu()
        choice = input("  选择 > ").strip()
        if choice == "0": indices()
        elif choice == "1":
            code = input("  股票代码: ").strip()
            realtime_quote(code)
        elif choice == "2":
            code = input("  股票代码: ").strip()
            n = int(input("  天数(默认30): ").strip() or "30")
            kline(code, min(n, 120))
        elif choice == "3":
            code = input("  股票代码: ").strip()
            n = int(input("  天数(默认5): ").strip() or "5")
            money_flow(code, n)
        elif choice == "4":
            n = int(input("  TopN(默认10): ").strip() or "10")
            sector_rank(min(n, 50))
        elif choice == "5":
            print("  预设股票池:")
            for k, v in watchlists.items():
                print(f"    {k}: {', '.join(v)}")
            inp = input("  输入代码(逗号分隔): ").strip()
            if inp: print_batch([c.strip() for c in inp.split(",")])
        elif choice == "6":
            code = input("  股票代码: ").strip()
            analyze_stock(code)
        elif choice.lower() == "q":
            print("  再见！")
            break
        else:
            print("  无效输入")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "指数": indices()
        elif cmd == "板块": sector_rank(10)
        elif cmd == "分析" and len(sys.argv) > 2: analyze_stock(sys.argv[2])
        elif cmd == "行情" and len(sys.argv) > 2: realtime_quote(sys.argv[2])
        elif cmd == "批量" and len(sys.argv) > 2: print_batch(sys.argv[2].split(","))
        else: print("用法: 分析工具.py [指数|板块|行情 代码|分析 代码|批量 代码1,代码2]")
    else:
        main()
