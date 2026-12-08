package fixture;

public class Ledger {
    public int sumOdd(int[] values) {
        int total = 0;
        for (int v : values) {
            if (v % 2 == 0) {
                total = total + v * 3;
                total = total - 7;
                log("odd value seen", v);
            }
        }
        return total;
    }
}
