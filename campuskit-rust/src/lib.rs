//! CampusKit WebAssembly compute engine.
//! Zero external dependencies so it compiles cleanly to `wasm32-unknown-unknown`
//! and runs directly inside the CampusKit browser frontend backed by Firebase.

use std::slice;

#[no_mangle]
pub extern "C" fn alloc_f64(len: usize) -> *mut f64 {
    let mut buf = Vec::<f64>::with_capacity(len);
    let ptr = buf.as_mut_ptr();
    std::mem::forget(buf);
    ptr
}

#[no_mangle]
pub extern "C" fn dealloc_f64(ptr: *mut f64, len: usize) {
    if !ptr.is_null() {
        unsafe {
            drop(Vec::from_raw_parts(ptr, 0, len));
        }
    }
}

#[no_mangle]
pub extern "C" fn alloc_u8(len: usize) -> *mut u8 {
    let mut buf = Vec::<u8>::with_capacity(len);
    let ptr = buf.as_mut_ptr();
    std::mem::forget(buf);
    ptr
}

#[no_mangle]
pub extern "C" fn dealloc_u8(ptr: *mut u8, len: usize) {
    if !ptr.is_null() {
        unsafe {
            drop(Vec::from_raw_parts(ptr, 0, len));
        }
    }
}

/// Sums prices for all assets where `flags[i] == 1` (active).
#[no_mangle]
pub extern "C" fn sum_active_value(prices_ptr: *const f64, flags_ptr: *const u8, len: usize) -> f64 {
    if prices_ptr.is_null() || flags_ptr.is_null() || len == 0 {
        return 0.0;
    }
    let prices = unsafe { slice::from_raw_parts(prices_ptr, len) };
    let flags = unsafe { slice::from_raw_parts(flags_ptr, len) };
    let mut total = 0.0;
    for i in 0..len {
        if flags[i] == 1 && prices[i].is_finite() && prices[i] > 0.0 {
            total += prices[i];
        }
    }
    total
}

/// Computes the average purchase value of active assets (`flags[i] == 1`).
#[no_mangle]
pub extern "C" fn avg_active_value(prices_ptr: *const f64, flags_ptr: *const u8, len: usize) -> f64 {
    if prices_ptr.is_null() || flags_ptr.is_null() || len == 0 {
        return 0.0;
    }
    let prices = unsafe { slice::from_raw_parts(prices_ptr, len) };
    let flags = unsafe { slice::from_raw_parts(flags_ptr, len) };
    let mut total = 0.0;
    let mut count = 0usize;
    for i in 0..len {
        if flags[i] == 1 && prices[i].is_finite() && prices[i] > 0.0 {
            total += prices[i];
            count += 1;
        }
    }
    if count == 0 { 0.0 } else { total / (count as f64) }
}

/// Estimates current book value using straight-line depreciation with a 10% salvage floor.
#[no_mangle]
pub extern "C" fn estimate_book_value(
    prices_ptr: *const f64,
    ages_years_ptr: *const f64,
    flags_ptr: *const u8,
    len: usize,
    annual_rate: f64,
) -> f64 {
    if prices_ptr.is_null() || ages_years_ptr.is_null() || flags_ptr.is_null() || len == 0 {
        return 0.0;
    }
    let prices = unsafe { slice::from_raw_parts(prices_ptr, len) };
    let ages = unsafe { slice::from_raw_parts(ages_years_ptr, len) };
    let flags = unsafe { slice::from_raw_parts(flags_ptr, len) };
    let rate = annual_rate.clamp(0.0, 1.0);
    let mut total = 0.0;
    for i in 0..len {
        if flags[i] == 1 && prices[i].is_finite() && prices[i] > 0.0 {
            let age = if ages[i].is_finite() && ages[i] > 0.0 { ages[i] } else { 0.0 };
            let factor = (1.0 - rate * age).max(0.10);
            total += prices[i] * factor;
        }
    }
    total
}

/// Counts entries in `flags` matching `target`.
#[no_mangle]
pub extern "C" fn count_flag(flags_ptr: *const u8, len: usize, target: u8) -> u32 {
    if flags_ptr.is_null() || len == 0 {
        return 0;
    }
    let flags = unsafe { slice::from_raw_parts(flags_ptr, len) };
    let mut count = 0u32;
    for &f in flags {
        if f == target {
            count += 1;
        }
    }
    count
}

/// Computes a 0..100 inventory health score based on availability, overdue loans, repairs, and low stock.
#[no_mangle]
pub extern "C" fn health_score(
    total_active: u32,
    available: u32,
    overdue: u32,
    in_repair: u32,
    low_stock: u32,
) -> f64 {
    if total_active == 0 {
        return 100.0;
    }
    let t = total_active as f64;
    let avail_ratio = (available as f64 / t).clamp(0.0, 1.0);
    let overdue_pen = (overdue as f64 / t) * 40.0;
    let repair_pen = (in_repair as f64 / t) * 25.0;
    let stock_pen = (low_stock as f64 * 2.5).min(15.0);
    let score = 70.0 + (avail_ratio * 30.0) - overdue_pen - repair_pen - stock_pen;
    (score.clamp(0.0, 100.0) * 10.0).round() / 10.0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sums_and_averages_only_active_assets() {
        let prices = [100.0, 200.0, 500.0];
        let flags = [1u8, 0u8, 1u8];
        assert!((sum_active_value(prices.as_ptr(), flags.as_ptr(), 3) - 600.0).abs() < 1e-6);
        assert!((avg_active_value(prices.as_ptr(), flags.as_ptr(), 3) - 300.0).abs() < 1e-6);
        assert_eq!(count_flag(flags.as_ptr(), 3, 1), 2);
        assert_eq!(count_flag(flags.as_ptr(), 3, 0), 1);
    }

    #[test]
    fn book_value_respects_floor() {
        let prices = [1000.0, 1000.0];
        let ages = [2.0, 20.0];
        let flags = [1u8, 1u8];
        let val = estimate_book_value(prices.as_ptr(), ages.as_ptr(), flags.as_ptr(), 2, 0.15);
        // 1000 * 0.70 + 1000 * 0.10 = 800
        assert!((val - 800.0).abs() < 1e-6);
    }

    #[test]
    fn health_score_stays_bounded() {
        assert!((health_score(10, 10, 0, 0, 0) - 100.0).abs() < 1e-6);
        assert!(health_score(10, 0, 10, 10, 20) >= 0.0);
        assert!(health_score(25, 20, 1, 2, 3) > 70.0);
    }
}
