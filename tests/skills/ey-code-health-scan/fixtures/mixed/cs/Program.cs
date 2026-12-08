public class Program {
    public int Count { get { return 1; } }

    public int Run(int[] xs) {
        foreach (var x in xs) {
            if (x > 0 || x < -5) { return x; }
        }
        return 0;
    }
}
