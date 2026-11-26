import java.awt.Point;
import java.io.File;
import ua.stetsenkoinna.graphnet.GraphPetriObjModel;
import ua.stetsenkoinna.graphnet.GraphPetriObject;
import ua.stetsenkoinna.petriobj.PetriObjLink;
import ua.stetsenkoinna.pnml.PnmlModelGenerator;
import ua.stetsenkoinna.pnml.PnmlModelParser;

/** Збирає ПОМ «Camera + Server» з окремих мереж і зберігає її у PNML редактора. */
public class BuildPom {
    public static void main(String[] args) throws Exception {
        GraphPetriObject camera = object(args[0], "Camera ×600", new Point(40, 40));
        GraphPetriObject server = object(args[1], "Server", new Point(560, 40));
        GraphPetriObjModel model = new GraphPetriObjModel("image_server_pom");
        int c = model.addObject(camera);
        int s = model.addObject(server);
        model.addLink(PetriObjLink.placeFusion(c, index(camera, "буфер"), s, index(server, "буфер")));
        new PnmlModelGenerator().generate(model, new File(args[2]));
        System.out.println(model);
    }

    private static GraphPetriObject object(String path, String name, Point at) throws Exception {
        GraphPetriObject src = new PnmlModelParser().parse(new File(path)).getObject(0);
        return new GraphPetriObject(name, src.getGraphNet(), 0, at, null);
    }

    private static int index(GraphPetriObject obj, String place) {
        for (int i = 0; i < obj.getPlaceCount(); i++) {
            if (obj.getPlaceName(i).equals(place)) return i;
        }
        throw new IllegalArgumentException(place);
    }
}
