import restaurants from './restaurants.json';
import hospitals from './hospitals.json';
import schools from './schools.json';

export const allInfoData = [
  ...restaurants,
  ...hospitals,
  ...schools,
];

export { restaurants, hospitals, schools };
