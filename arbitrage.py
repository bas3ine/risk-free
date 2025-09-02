import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
import matplotlib.ticker as mticker
from tqdm import tqdm

# --- เพิ่ม: ตั้งค่าฟอนต์ภาษาไทย ---
plt.rcParams['font.family'] = 'Tahoma'
plt.rcParams['axes.unicode_minus'] = False
# ------------------------------------

# --- 1. ตั้งค่าพารามิเตอร์เริ่มต้น ---
INITIAL_CAPITAL = 100000
ETH_START_PRICE = 5000
REBALANCE_FEE_PERCENT = 0.05

# --- 2. คำนวณค่าคงที่ต่างๆ ---
capital_for_lp = INITIAL_CAPITAL / 2
capital_for_hedge = INITIAL_CAPITAL / 2
initial_eth_in_lp = (capital_for_lp / 2) / ETH_START_PRICE
initial_usdc_in_lp = capital_for_lp / 2
short_position_size_static = capital_for_lp / 2
K_CONSTANT = initial_eth_in_lp * initial_usdc_in_lp

# สร้างช่วงราคา ETH สำหรับแกน X
eth_price_range = np.linspace(ETH_START_PRICE * 0.5, ETH_START_PRICE * 1.5, 100)

# --- 3. ฟังก์ชันคำนวณ (Static Hedge) ---
def calculate_static_hedge_as_percentage(eth_prices, lp_fee_apr, funding_rate_per_8h, sim_days):
    # แปลง funding rate ต่อ 8 ชม. -> ต่อปี
    funding_rate_apy = (funding_rate_per_8h / 100) * 3 * 365
    
    price_ratio = eth_prices / ETH_START_PRICE
    
    lp_value = capital_for_lp * (2 * np.sqrt(price_ratio)) / (1 + price_ratio)
    futures_pnl = short_position_size_static * (1 - price_ratio)
    fee_income = capital_for_lp * lp_fee_apr * (sim_days / 365)
    funding_income = short_position_size_static * funding_rate_apy * (sim_days / 365)
    
    base_portfolio_value = lp_value + futures_pnl + capital_for_hedge
    net_portfolio_value = base_portfolio_value + fee_income + funding_income
    
    net_portfolio_growth_percent = ((net_portfolio_value - INITIAL_CAPITAL) / INITIAL_CAPITAL) * 100
    return net_portfolio_growth_percent

# --- 4. ฟังก์ชันใหม่: จำลอง Dynamic Hedging ---
def simulate_dynamic_hedge(final_eth_price, lp_fee_apr, funding_rate_per_8h, sim_days):
    # แปลง funding rate ต่อ 8 ชม. -> ต่อปี
    funding_rate_apy = (funding_rate_per_8h / 100) * 3 * 365
    
    daily_prices = np.linspace(ETH_START_PRICE, final_eth_price, int(sim_days) + 1)
    
    eth_in_lp = initial_eth_in_lp
    usdc_in_lp = initial_usdc_in_lp
    short_position_size = short_position_size_static
    accumulated_rebalance_cost = 0
    
    for i in range(1, len(daily_prices)):
        today_price = daily_prices[i]
        
        eth_in_lp = np.sqrt(K_CONSTANT / today_price)
        usdc_in_lp = np.sqrt(K_CONSTANT * today_price)
        
        current_eth_value_in_lp = eth_in_lp * today_price
        hedge_imbalance = current_eth_value_in_lp - short_position_size
        
        if abs(hedge_imbalance) > 0.01:
            cost = abs(hedge_imbalance) * (REBALANCE_FEE_PERCENT / 100)
            accumulated_rebalance_cost += cost
            short_position_size = current_eth_value_in_lp
            
    fee_income = capital_for_lp * lp_fee_apr * (sim_days / 365)
    funding_income = capital_for_lp * funding_rate_apy * (sim_days / 365)
    
    final_portfolio_value_dynamic = INITIAL_CAPITAL + fee_income + funding_income - accumulated_rebalance_cost
    
    return ((final_portfolio_value_dynamic - INITIAL_CAPITAL) / INITIAL_CAPITAL) * 100

# --- ตั้งค่า Figure, Axes, และ Sliders ---
fig, ax = plt.subplots(figsize=(14, 9))
plt.subplots_adjust(bottom=0.35)

initial_lp_apr = 0.15
# *** แก้ไข: กำหนดค่าเริ่มต้นเป็น % ต่อ 8 ชั่วโมง ***
initial_funding_rate_per_8h = 0.01 # ค่าเริ่มต้นปกติ +0.01%
initial_sim_days = 90

# --- คำนวณและพล็อตเส้นต่างๆ ครั้งแรก ---
static_hedge_data_pct = calculate_static_hedge_as_percentage(eth_price_range, initial_lp_apr, initial_funding_rate_per_8h, initial_sim_days)
dynamic_hedge_data_pct = [simulate_dynamic_hedge(price, initial_lp_apr, initial_funding_rate_per_8h, initial_sim_days) for price in tqdm(eth_price_range, desc="Simulating Dynamic Hedge")]

line_static, = ax.plot(eth_price_range, static_hedge_data_pct, label='Hedged Portfolio (Static)', color='orange', linestyle='--', linewidth=2.5)
line_dynamic, = ax.plot(eth_price_range, dynamic_hedge_data_pct, label='Hedged Portfolio (Dynamic Daily)', color='green', linewidth=2.5)
ax.axhline(y=0, color='black', linestyle=':', label='เงินทุนเริ่มต้น (0% Growth)')
ax.axvline(x=ETH_START_PRICE, color='grey', linestyle='-', alpha=0.7)

# --- สร้าง Sliders ---
ax_fee = plt.axes([0.25, 0.20, 0.65, 0.03])
ax_funding = plt.axes([0.25, 0.15, 0.65, 0.03])
ax_days = plt.axes([0.25, 0.10, 0.65, 0.03])

slider_fee = Slider(ax=ax_fee, label='LP Fee APR (%)', valmin=0, valmax=50, valinit=initial_lp_apr * 100, valstep=1)

# *** แก้ไข Slider ของ Funding Rate ทั้งหมดที่นี่ ***
slider_funding = Slider(
    ax=ax_funding,
    label='Funding Rate / 8h (%)', # เปลี่ยนชื่อ Label
    valmin=-0.1,         # ช่วงค่าใหม่: -0.1%
    valmax=0.1,          # ช่วงค่าใหม่: +0.1%
    valinit=initial_funding_rate_per_8h, # ค่าเริ่มต้น
    valstep=0.001,       # ความละเอียดสูงขึ้น
    valfmt='%.3f%%'      # รูปแบบการแสดงผลทศนิยม 3 ตำแหน่ง
)

slider_days = Slider(ax=ax_days, label='Simulation Days', valmin=10, valmax=365, valinit=initial_sim_days, valstep=5)

# --- ฟังก์ชัน Update สำหรับ Sliders ---
def update(val):
    current_lp_apr = slider_fee.val / 100
    # ดึงค่าจาก Slider เป็น % ต่อ 8 ชม. โดยตรง
    current_funding_rate_per_8h = slider_funding.val
    current_sim_days = slider_days.val
    
    new_static_data = calculate_static_hedge_as_percentage(eth_price_range, current_lp_apr, current_funding_rate_per_8h, current_sim_days)
    line_static.set_ydata(new_static_data)
    
    new_dynamic_data = [simulate_dynamic_hedge(price, current_lp_apr, current_funding_rate_per_8h, current_sim_days) for price in tqdm(eth_price_range, desc="Recalculating...")]
    line_dynamic.set_ydata(new_dynamic_data)
    
    ax.set_title(f'จำลองผลตอบแทน Delta-Neutral Farming (ที่ {int(current_sim_days)} วัน)', fontsize=16)
    # อัปเดต Label ของเส้นกราฟ
    line_static.set_label(f'Static Hedge (Fee {slider_fee.val:.0f}%, Funding {slider_funding.val:.3f}%/8h)')
    line_dynamic.set_label(f'Dynamic Hedge (Fee {slider_fee.val:.0f}%, Funding {slider_funding.val:.3f}%/8h)')
    ax.legend()
    
    fig.canvas.draw_idle()

# --- เชื่อม Sliders กับฟังก์ชัน Update ---
slider_fee.on_changed(update)
slider_funding.on_changed(update)
slider_days.on_changed(update)

# --- ตั้งค่ากราฟและแสดงผล ---
ax.set_xlabel('ราคา ETH ปลายทาง ($)', fontsize=12)
ax.set_ylabel('ผลตอบแทนของพอร์ต (%)', fontsize=12)
formatter_y = mticker.FuncFormatter(lambda y, p: f'{y:.2f}%')
ax.yaxis.set_major_formatter(formatter_y)
formatter_x = mticker.FuncFormatter(lambda x, p: f'${x:,.0f}')
ax.xaxis.set_major_formatter(formatter_x)
ax.legend()
plt.grid(True)
plt.show()