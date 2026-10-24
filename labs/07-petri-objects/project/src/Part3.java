import java.io.File;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import ua.stetsenkoinna.petriobj.PetriObjModel;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriSim;
import ua.stetsenkoinna.petriobj.PetriT;

/** П.3: два мікроавтобуси між двома кінцевими пунктами, вибір місткості n. */
public class Part3 {
    static double DAY = 600;
    static int REPS = 200;
    static final int FARE = 20, QUEUE_MAX = 30, MAX_SEATS = 25;
    static final double ARRIVAL = 0.5, ARRIVAL_DEV = 0.2, UNLOAD = 5, UNLOAD_DEV = 1;
    static final double WIDTH = 2000, ROW = 360;

    static double[] at(int city, double x, double y) {
        // пункт 2 – дзеркало пункту 1
        return new double[] {city == 1 ? x + 60 : WIDTH - 60 - x, y};
    }

    /** Зупинка: пасажир стає в чергу або, якщо в ній уже 30, іде на інший маршрут. */
    static Net stop(int c) {
        Net n = new Net("Зупинка " + c);
        double[] p;
        p = at(c, 40, ROW);
        PetriP gen = n.place("генератор " + c, 1, p[0], p[1]);
        p = at(c, 130, ROW);
        PetriT arrive = n.transition("надходження " + c, "unif", ARRIVAL, ARRIVAL_DEV, p[0], p[1]);
        p = at(c, 260, ROW);
        PetriP passenger = n.place("пасажир " + c, 0, p[0], p[1]);
        p = at(c, 430, ROW);
        PetriT join = n.transition("стати в чергу " + c, 0, p[0], p[1]);
        p = at(c, 600, ROW);
        PetriP queue = n.place("черга " + c, 0, p[0], p[1]);
        p = at(c, 370, 200);
        PetriT leave = n.transition("піти на інший маршрут " + c, 0, p[0], p[1]);
        leave.setPriority(1);
        p = at(c, 580, 70);
        PetriP lost = n.place("втрачені пасажири " + c, 0, p[0], p[1]);
        n.arc(gen, arrive);
        n.arc(arrive, gen);
        n.arc(arrive, passenger);
        n.arc(passenger, join);
        n.arc(join, queue);
        n.arc(passenger, leave);
        n.info(queue, leave, QUEUE_MAX);
        n.arc(leave, lost);
        return n;
    }

    /**
     * Мікроавтобус на n місць: посадка з черги кінцевого пункту, відправлення заповненим,
     * рейс, висадка і те саме у зворотному напрямку.
     */
    static Net bus(String name, int seats, double route, double dev, int startCity) {
        Net n = new Net("Мікроавтобус " + name);
        PetriP carried = n.place("перевезено " + name, 0, WIDTH / 2 - 300, ROW / 2);
        PetriP[] free = new PetriP[3], arrived = new PetriP[3];
        PetriT[] depart = new PetriT[3], unload = new PetriT[3];
        for (int c = 1; c <= 2; c++) {
            double[] p = at(c, 370, ROW);
            PetriP queue = n.place("черга " + c, 0, p[0], p[1]);
            p = ring(c, 560, 300);
            int mark = c == startCity ? seats : 0;
            free[c] = n.place("вільні місця " + name + " " + c, mark, p[0], p[1]);
            p = ring(c, 480, 180);
            PetriT board = n.transition("посадка в " + name + " " + c, 0, p[0], p[1]);
            p = ring(c, 560, 60);
            PetriP inside = n.place("у салоні " + name + " " + c, 0, p[0], p[1]);
            p = ring(c, WIDTH / 2 - 60, 60);
            String trip = "переїзд " + name + " " + c + "→" + (3 - c);
            depart[c] = n.transition(trip, "unif", route, dev, p[0], p[1]);
            p = ring(c, 780, 300);
            arrived[c] = n.place("прибув " + name + " " + c, 0, p[0], p[1]);
            p = ring(c, 670, 300);
            String drop = "висадка " + name + " " + c;
            unload[c] = n.transition(drop, "unif", UNLOAD, UNLOAD_DEV, p[0], p[1]);
            n.arc(queue, board);
            n.arc(free[c], board);
            n.arc(board, inside);
            n.arc(inside, depart[c], seats);
            n.arc(depart[c], carried, seats);
        }
        for (int c = 1; c <= 2; c++) {
            n.arc(depart[c], arrived[3 - c]);
            n.arc(arrived[c], unload[c]);
            n.arc(unload[c], free[c], seats);
        }
        return n;
    }

    /** Кільце автобуса: верхній бік – рейс 1→2, нижній – 2→1, пункт 2 повернуто на 180°. */
    static double[] ring(int city, double x, double y) {
        return new double[] {at(city, x, y)[0], city == 1 ? y : ROW - y};
    }

    static Spec model(int seats) {
        Spec s = new Spec("Мікроавтобуси, n = " + seats);
        int[] stops = new int[3];
        for (int c = 1; c <= 2; c++) stops[c] = s.add("Зупинка " + c, stop(c));
        // A має вищий пріоритет: коли вільні обидва автобуси, пасажир сідає в A
        int a = s.add("Мікроавтобус A", bus("A", seats, 20, 5, 1), 1);
        int b = s.add("Мікроавтобус B", bus("B", seats, 30, 5, 2), 0);
        for (int bus : List.of(a, b)) {
            for (int c = 1; c <= 2; c++) s.share(bus, stops[c], "черга " + c);
        }
        return s;
    }

    static Map<String, Double> run(int seats) {
        PetriObjModel model = model(seats).model();
        model.go(DAY);
        Map<String, PetriP> places = new LinkedHashMap<>();
        for (PetriSim sim : model.getListObj()) {
            for (PetriP p : sim.getListPositionsForStatistica()) places.putIfAbsent(p.getName(), p);
        }
        double carriedA = places.get("перевезено A").getMark(), carriedB = places.get("перевезено B").getMark();
        double inCabin = 0, cabinArea = 0, queueArea = 0, lost = 0;
        for (String bus : List.of("A", "B")) {
            for (int c = 1; c <= 2; c++) {
                PetriP cabin = places.get("у салоні " + bus + " " + c);
                inCabin += cabin.getMark();
                cabinArea += cabin.getMean() * DAY;
            }
        }
        for (int c = 1; c <= 2; c++) {
            queueArea += places.get("черга " + c).getMean() * DAY;
            lost += places.get("втрачені пасажири " + c).getMark();
        }
        double boarded = carriedA + carriedB + inCabin;
        double income = FARE * (carriedA + carriedB);
        Map<String, Double> m = new LinkedHashMap<>();
        // пасажири-маркери не розрізняються, тож середній час – за формулою Літтла
        m.put("wait", queueArea / boarded);
        m.put("cabin", cabinArea / boarded);
        m.put("queue", queueArea / DAY / 2);
        m.put("carried_A", carriedA);
        m.put("carried_B", carriedB);
        m.put("lost", lost);
        m.put("lost_share", lost / (boarded + lost));
        m.put("income", income);
        m.put("net", income - FARE * lost);
        return m;
    }

    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.ROOT);
        if (args.length == 2) {
            DAY = Double.parseDouble(args[0]);
            REPS = Integer.parseInt(args[1]);
        }
        Map<String, Object> table = new LinkedHashMap<>();
        int best = 0;
        double bestWait = Double.MAX_VALUE;
        System.out.printf("Мікроавтобуси: %d прогонів по %.0f хв на кожне n%n%n", REPS, DAY);
        System.out.printf("%2s %16s %8s %6s %10s %10s %9s %8s %13s%n",
            "n", "W черга, хв", "W салон", "черга", "перевез A", "перевез B", "втрачено", "виручка", "мінус втрати");
        for (int n = 1; n <= MAX_SEATS; n++) {
            final int seats = n;
            var e = Stats.replicate(REPS, () -> run(seats));
            table.put("" + n, e);
            if (e.get("wait").mean() < bestWait) {
                bestWait = e.get("wait").mean();
                best = n;
            }
            System.out.printf("%2d %16s %8.2f %6.1f %10.1f %10.1f %9.1f %8.0f %13.0f%n", n,
                e.get("wait").show("%.2f"), e.get("cabin").mean(), e.get("queue").mean(),
                e.get("carried_A").mean(), e.get("carried_B").mean(), e.get("lost").mean(),
                e.get("income").mean(), e.get("net").mean());
        }
        System.out.printf("%nмінімальний час очікування в черзі: n = %d, %.2f хв%n", best, bestWait);

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("day", DAY);
        json.put("reps", REPS);
        json.put("best", best);
        json.put("table", table);
        Stats.save("part3.json", json);
        model(MAX_SEATS).saveStructure("part3_structure.json");
        Spec.resetCounters();
        stop(1).export(new File("out/part3_class_stop.pnml"));
        Spec.resetCounters();
        bus("A", MAX_SEATS, 20, 5, 1).export(new File("out/part3_class_bus.pnml"));
    }
}
