package fixture;

public class Billing {
    // if (fake) { this comment must not count }
    public int tier(int amount, boolean vip, boolean blocked) {
        String label = "if (x) && y || z ? a : b";
        if (blocked) {
            return 0;
        }
        if (amount > 1000 && vip) {
            return 3;
        } else if (amount > 500 || vip) {
            return 2;
        }
        for (int i = 0; i < amount; i++) {
            if (i % 2 == 0) {
                continue;
            }
        }
        while (amount > 10) {
            amount = amount / 2;
        }
        switch (amount) {
            case 1: return 1;
            case 2: return 2;
            default: return vip ? 4 : 5;
        }
    }

    public int sumEven(int[] values) {
        int total = 0;
        for (int v : values) {
            if (v % 2 == 0) {
                total = total + v * 2;
                total = total - 1;
                log("even value seen", v);
            }
        }
        return total;
    }
}
